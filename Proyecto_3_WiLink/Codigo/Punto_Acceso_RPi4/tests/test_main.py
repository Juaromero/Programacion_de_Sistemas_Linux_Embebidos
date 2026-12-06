"""Pruebas unitarias del backend del portal (main.py, servicio gt-backend).

Necesitan FastAPI y httpx (el entorno /opt/gt/venv de la Pi + `pip install httpx`).
Si no están instalados, estas pruebas se SALTAN (no fallan). En el PC:
    python3 -m venv /tmp/venv-gt && /tmp/venv-gt/bin/pip install -r requirements.txt httpx
    /tmp/venv-gt/bin/python -m unittest discover -s tests -v
Usan una base temporal y contraseñas de prueba (ver apoyo.py): no tocan /opt/gt/data.
"""

import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import apoyo  # noqa: E402

try:
    from fastapi.testclient import TestClient
    import main
except ImportError as error:   # sin fastapi/httpx
    main = None
    MOTIVO = f"falta una dependencia del backend ({error.name})"
else:
    MOTIVO = ""

IP_A = {"X-Real-IP": "192.168.50.95"}
IP_B = {"X-Real-IP": "192.168.50.96"}


def reporte(**cambios):
    datos = {"org": "policia", "situacion": "robo", "descripcion": "Prueba T7",
             "sector": "Bloque H", "reporter_name": "Juan"}
    datos.update(cambios)
    return datos


@unittest.skipIf(main is None, MOTIVO)
class Base(unittest.TestCase):
    def setUp(self):
        self.c = TestClient(main.app)
        main.report_window._hits.clear()
        main.login_window._hits.clear()


class CrearReporte(Base):
    def test_policia_robo_se_guarda_como_tipo_p(self):
        r = self.c.post("/api/reports", json=reporte(), headers=IP_A)
        self.assertEqual(r.status_code, 201, r.text)
        d = r.json()
        self.assertRegex(d["id"], r"^NUBIA-\d{6}$")
        self.assertEqual((d["tipo"], d["organismo"], d["situacion_nombre"]), ("P", "Policia", "Robo en curso"))
        self.assertEqual((d["delivery"], d["recibido"]), ("en_cola", False))

    def test_la_situacion_decide_el_tipo(self):
        casos = [("bomberos", "inundacion", "R"), ("bomberos", "fuga_gas", "F"), ("bomberos", "arbol_caido", "I"),
                 ("salud", "parto", "S"), ("policia", None, "P"), ("bomberos", None, "F")]
        for org, sit, tipo in casos:
            with self.subTest(org=org, sit=sit):
                main.report_window._hits.clear()
                r = self.c.post("/api/reports", json=reporte(org=org, situacion=sit), headers=IP_A)
                self.assertEqual(r.json()["tipo"], tipo)

    def test_sin_organismo_usa_el_tipo_heredado(self):
        r = self.c.post("/api/reports", json=reporte(org=None, situacion=None, tipo="rescate"), headers=IP_A)
        self.assertEqual(r.json()["tipo"], "R")

    def test_los_ids_son_consecutivos(self):
        a = self.c.post("/api/reports", json=reporte(), headers=IP_A).json()["id"]
        b = self.c.post("/api/reports", json=reporte(), headers=IP_A).json()["id"]
        self.assertEqual(int(b.split("-")[1]), int(a.split("-")[1]) + 1)

    def test_validaciones(self):
        malos = {
            "organismo inexistente": reporte(org="ejercito"),
            "situación de otro organismo": reporte(org="salud", situacion="robo"),
            "descripción corta": reporte(descripcion="hey"),
            "sin nombre": reporte(reporter_name=" "),
            "prioridad inválida": reporte(priority="urgente"),
            "tipo inválido": reporte(org=None, situacion=None, tipo="X"),
        }
        for caso, datos in malos.items():
            with self.subTest(caso=caso):
                self.assertEqual(self.c.post("/api/reports", json=datos, headers=IP_A).status_code, 422)

    def test_la_consulta_publica_no_expone_nombre_ni_contacto(self):
        d = self.c.post("/api/reports", json=reporte(contact="3001234567"), headers=IP_A).json()
        r = self.c.get(f"/api/reports/{d['id']}")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("reporter_name", r.json())
        self.assertNotIn("contact", r.json())
        self.assertNotIn("3001234567", r.text)
        self.assertEqual(self.c.get("/api/reports/NUBIA-999999").status_code, 404)


class LimiteDeReportes(Base):
    """Tarea 3: 5 reportes por cliente cada 10 min; el 6.º -> 429 con Retry-After."""

    def test_sexto_reporte_recibe_429(self):
        for i in range(main.REPORT_LIMIT):
            self.assertEqual(self.c.post("/api/reports", json=reporte(), headers=IP_A).status_code, 201, i)
        r = self.c.post("/api/reports", json=reporte(), headers=IP_A)
        self.assertEqual(r.status_code, 429)
        self.assertGreater(int(r.headers["Retry-After"]), 0)
        self.assertIn("Espera unos minutos", r.json()["detail"])

    def test_el_limite_es_por_celular(self):
        for _ in range(main.REPORT_LIMIT):
            self.c.post("/api/reports", json=reporte(), headers=IP_A)
        self.assertEqual(self.c.post("/api/reports", json=reporte(), headers=IP_B).status_code, 201)

    def test_los_rechazados_no_gastan_cupo(self):
        for _ in range(10):
            self.c.post("/api/reports", json=reporte(descripcion="no"), headers=IP_A)
        self.assertEqual(self.c.post("/api/reports", json=reporte(), headers=IP_A).status_code, 201)


@unittest.skipIf(main is None, MOTIVO)
class VentanaDeslizante(unittest.TestCase):
    def test_rate_window(self):
        w = main.RateWindow(limit=2, window_s=600)
        self.assertIsNone(w.retry_after("k"))
        w.hit("k")
        w.hit("k")
        self.assertGreater(w.retry_after("k"), 0)
        self.assertIsNone(w.retry_after("otra"))
        w.clear("k")
        self.assertIsNone(w.retry_after("k"))

    def test_los_eventos_viejos_salen_de_la_ventana(self):
        w = main.RateWindow(limit=1, window_s=0)
        w.hit("k")
        self.assertIsNone(w.retry_after("k"))


class Login(Base):
    """Tarea 4: límite de intentos por IP y por usuario+IP, sesiones de 12 h."""

    def entrar(self, clave, headers=IP_A, usuario="bomberos"):
        return self.c.post("/api/auth/login", json={"username": usuario, "password": clave}, headers=headers)

    def test_clave_correcta_da_token_y_me_responde(self):
        r = self.entrar("prueba-bomberos-1")
        self.assertEqual(r.status_code, 200)
        token = r.json()["token"]
        me = self.c.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me.json(), {"username": "bomberos", "role": "responder", "org": "bomberos"})

    def test_sin_token_o_token_falso(self):
        self.assertEqual(self.c.get("/api/me").status_code, 401)
        self.assertEqual(self.c.get("/api/me", headers={"Authorization": "Bearer falso"}).status_code, 401)

    def test_cinco_fallos_bloquean_y_el_sexto_recibe_429(self):
        for _ in range(main.LOGIN_MAX_FAILS):
            self.assertEqual(self.entrar("mala").status_code, 401)
        self.assertEqual(self.entrar("prueba-bomberos-1").status_code, 429)

    def test_un_celular_no_bloquea_al_organismo_en_otro(self):
        for _ in range(main.LOGIN_MAX_FAILS):
            self.entrar("mala", headers=IP_A)
        self.assertEqual(self.entrar("prueba-bomberos-1", headers=IP_B).status_code, 200)

    def test_usuario_inexistente_responde_igual(self):
        r1 = self.entrar("mala", usuario="nadie")
        r2 = self.entrar("mala")
        self.assertEqual((r1.status_code, r1.json()), (r2.status_code, r2.json()))

    def test_sesion_de_mas_de_12_horas_vence(self):
        token = self.entrar("prueba-bomberos-1").json()["token"]
        con = sqlite3.connect(os.environ["GT_DB_PATH"])
        con.execute("UPDATE sessions SET created_at='2000-01-01T00:00:00+00:00' WHERE token=?", (token,))
        con.commit()
        con.close()
        self.assertEqual(self.c.get("/api/me", headers={"Authorization": f"Bearer {token}"}).status_code, 401)

    def test_organismo_solo_ve_sus_reportes(self):
        self.c.post("/api/reports", json=reporte(org="salud", situacion="parto"), headers=IP_B)
        self.c.post("/api/reports", json=reporte(), headers=IP_B)
        token = self.entrar("prueba-policia-1", usuario="policia").json()["token"]
        lista = self.c.get("/api/reports", headers={"Authorization": f"Bearer {token}"}).json()
        self.assertTrue(lista)
        self.assertEqual({r["org"] for r in lista}, {"policia"})


class Catalogo(Base):
    def test_orgs_para_el_formulario(self):
        d = self.c.get("/api/orgs").json()
        ids = {o["id"]: o for o in d["orgs"]}
        self.assertEqual(set(ids), {"bomberos", "salud", "policia"})
        self.assertIn({"id": "robo", "nombre": "Robo en curso"}, ids["policia"]["situaciones"])
        self.assertNotIn("tn", str(d))

    def test_health(self):
        d = self.c.get("/api/health").json()
        self.assertEqual((d["status"], d["point"]), ("ok", "LaNubia"))
        self.assertIn("pending_delivery", d["reports"])


if __name__ == "__main__":
    unittest.main()
