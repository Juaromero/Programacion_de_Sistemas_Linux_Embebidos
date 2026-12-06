"""Pruebas unitarias de mesh.py (gt-mesh): mensaje del contrato, respuestas del centro y cola.

No abre el puerto serie ni habla con el radio: solo prueba las funciones puras y la cola
SQLite sobre una base temporal.
"""

import os
import sqlite3
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
import apoyo  # noqa: E402

import mesh  # noqa: E402


class ConBase(unittest.TestCase):
    def setUp(self):
        self.ruta = apoyo.base_nueva(f"{self.id().split('.')[-1]}.db")
        mesh.DB_PATH = self.ruta

    def fila(self, report_id):
        con = sqlite3.connect(self.ruta)
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
        con.close()
        return row


class Limpieza(unittest.TestCase):
    def test_sanitise(self):
        self.assertEqual(mesh.sanitise("Árbol caído  en la vía"), "Arbol_caido_en_la_via")
        self.assertEqual(mesh.sanitise('a|b;c"d'), "abcd")
        self.assertEqual(mesh.sanitise("linea 1\nlinea\t2"), "linea_1_linea_2")
        self.assertEqual(mesh.sanitise(None), "")
        self.assertEqual(mesh.sanitise("x\x00\x07y"), "xy")

    def test_point_code(self):
        self.assertEqual(mesh.point_code(), "LANUBIA")

    def test_turno_of(self):
        self.assertEqual(mesh.turno_of("NUBIA-000021"), 21)
        self.assertEqual(mesh.turno_of("NUBIA-000000"), 0)
        self.assertEqual(mesh.turno_of(""), 0)
        self.assertEqual(mesh.turno_of(None), 0)


class Mensaje(ConBase):
    """build_payload: PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle, <= 180 bytes."""

    def test_policia_robo_t7_tal_como_la_prueba_de_extremo_a_extremo(self):
        row = apoyo.insertar(self.ruta, id="NUBIA-000021", tipo="P", org="policia", situacion="robo",
                             description="Prueba T7", sector="Bloque H", reporter_name="Juan")
        self.assertEqual(mesh.build_payload(row), "LANUBIA|21|T7|C0|Bloque_H|Juan||Robo_en_curso:_Prueba_T7")

    def test_tipo_a_codigo(self):
        casos = {"S": "T1", "R": "T2", "F": "T3", "I": "T4", "O": "T6", "P": "T7", "B": "T6", "": "T6", "Z": "T6"}
        for i, (tipo, tn) in enumerate(casos.items(), start=1):
            with self.subTest(tipo=tipo):
                row = apoyo.insertar(self.ruta, id=f"NUBIA-{i:06d}", tipo=tipo)
                self.assertEqual(mesh.build_payload(row).split("|")[2], tn)

    def test_inundacion_lleva_su_nombre(self):
        row = apoyo.insertar(self.ruta, tipo="R", org="bomberos", situacion="inundacion", description="Calle 5")
        self.assertTrue(mesh.build_payload(row).endswith("|Inundacion:_Calle_5"))

    def test_sin_situacion_no_hay_prefijo(self):
        row = apoyo.insertar(self.ruta, tipo="S", description="Persona herida")
        self.assertTrue(mesh.build_payload(row).endswith("||Persona_herida"))

    def test_campos_vacios_tienen_valor_por_defecto(self):
        row = apoyo.insertar(self.ruta, sector="", location=None, reporter_name="")
        campos = mesh.build_payload(row).split("|")
        self.assertEqual((campos[4], campos[5]), ("Sin_sector", "Sin_nombre"))

    def test_usa_location_si_no_hay_sector(self):
        row = apoyo.insertar(self.ruta, sector=None, location="Porteria norte")
        self.assertEqual(mesh.build_payload(row).split("|")[4], "Porteria_norte")

    def test_texto_largo_cabe_y_conserva_la_situacion(self):
        row = apoyo.insertar(self.ruta, id="NUBIA-000099", tipo="P", org="policia",
                             situacion="violencia_intrafamiliar", description="palabra " * 60,
                             sector="S" * 100, reporter_name="N" * 100)
        p = mesh.build_payload(row)
        self.assertLessEqual(len(p.encode("ascii")), mesh.MAX_PAYLOAD)
        self.assertIn("|Violencia_intrafamiliar:_", p)
        self.assertEqual(len(p.split("|")), 8)

    def test_el_mensaje_no_lleva_espacios_ni_separadores_extra(self):
        row = apoyo.insertar(self.ruta, description='Hay "fuego"; corran | ya', sector="Zona 1", reporter_name="Ana María")
        p = mesh.build_payload(row)
        self.assertNotIn(" ", p)
        self.assertNotIn(";", p)
        self.assertEqual(p.count("|"), 7)

    def test_el_reenvio_es_identico(self):
        """payload_for guarda el texto la primera vez y luego lo reenvía igual (dedup del centro)."""
        mesh.ensure_schema()
        row = apoyo.insertar(self.ruta, description="Primera version")
        primero = mesh.payload_for(row)
        con = sqlite3.connect(self.ruta)
        con.execute("UPDATE reports SET description='Otra cosa' WHERE id='NUBIA-000001'")
        con.commit()
        con.close()
        self.assertEqual(mesh.payload_for(self.fila("NUBIA-000001")), primero)


@unittest.skipUnless(os.path.isfile(os.path.join(apoyo.CENTRO_DIR, "formato.py")), "no está el código del centro")
class ContratoConElCentro(ConBase):
    """Prueba de contrato: lo que arma la Pi lo acepta formato.py del centro sin errores."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, apoyo.CENTRO_DIR)
        import formato
        cls.formato = formato
        sys.path.remove(apoyo.CENTRO_DIR)

    def test_cada_situacion_del_portal_es_aceptada(self):
        from situaciones import SITUACIONES
        tipo_de = {"T1": "S", "T2": "R", "T3": "F", "T4": "I", "T6": "O", "T7": "P"}   # main.TN_TO_TIPO
        n = 0
        for org, items in SITUACIONES.items():
            for code, nombre, tn in items:
                n += 1
                with self.subTest(org=org, code=code):
                    row = apoyo.insertar(self.ruta, id=f"NUBIA-{n:06d}", tipo=tipo_de[tn], org=org,
                                         situacion=code, description="Descripción con tildes, ñ y \"comillas\"")
                    p = mesh.build_payload(row)
                    rep = self.formato.interpretar(p.encode("ascii"))
                    self.assertEqual(rep["numero"], n)
                    self.assertEqual(rep["tipo"], self.formato.SITUACIONES[tn][0])
                    self.assertTrue(rep["detalle"].startswith(mesh.sanitise(nombre).replace("_", " ")))
                    ok = self.formato.respuesta_ok(rep, "CR-0001").decode()
                    self.assertEqual(mesh.parse_responses(ok), [("ok", n, "CR-0001")])

    def test_mensaje_maximo_cabe_en_el_centro(self):
        row = apoyo.insertar(self.ruta, description="x" * 500, sector="s" * 200, reporter_name="n" * 200)
        p = mesh.build_payload(row)
        self.assertLessEqual(len(p), self.formato.MAX_BYTES)
        self.assertIsNotNone(self.formato.interpretar(p.encode("ascii")))


class Respuestas(unittest.TestCase):
    """parse_responses: OK/ERR solo cuentan al inicio de una línea y para este punto."""

    def test_ok(self):
        self.assertEqual(mesh.parse_responses("OK|LANUBIA|21|CR-0022"), [("ok", 21, "CR-0022")])

    def test_ok_con_prompt_y_a_salvo(self):
        self.assertEqual(mesh.parse_responses("> ok|LaNubia|3|as-0001\r\n"), [("ok", 3, "AS-0001")])

    def test_err_con_motivo(self):
        self.assertEqual(mesh.parse_responses("ERR|LANUBIA|9|situación 'T9' desconocida"),
                         [("err", 9, "situación 'T9' desconocida")])

    def test_el_eco_del_comando_no_cuenta(self):
        eco = "wisun socket_write 37 fd12:3456::b635:22ff:fe98:2361 1234 OK|LANUBIA|21|CR-0022"
        self.assertEqual(mesh.parse_responses(eco), [])

    def test_otro_punto_o_texto_en_medio_no_cuenta(self):
        self.assertEqual(mesh.parse_responses("OK|ENEA|21|CR-0022\nrecibido OK|LANUBIA|21|CR-0022"), [])

    def test_varias_respuestas(self):
        texto = "OK|LANUBIA|1|CR-0001\n> \nERR|LANUBIA|2|x\nOK|LANUBIA|3|CR-0003"
        self.assertEqual([k for k, _, _ in mesh.parse_responses(texto)], ["ok", "err", "ok"])


class Consola(unittest.TestCase):
    def test_parse_socket(self):
        self.assertEqual(mesh.parse_socket("wisun udp_client\r\r\n[Socket created: 37]\r\n> "), 37)
        self.assertIsNone(mesh.parse_socket("[Failed to allocate socket]"))
        self.assertIsNone(mesh.parse_socket(""))

    def test_parse_state(self):
        texto = "wisun.join_state = Operational (5)\nwisun.ip_address_global = fd12:3456::4e97:a1ff:fe68:d0de"
        self.assertEqual(mesh.parse_state(texto), ("Operational", "5", "fd12:3456::4e97:a1ff:fe68:d0de"))
        self.assertEqual(mesh.parse_state("nada"), (None, None, None))

    def test_is_error(self):
        self.assertTrue(mesh.is_error("[ERR] invalid socket"))
        self.assertTrue(mesh.is_error("Failed to send"))
        self.assertFalse(mesh.is_error("ERR|LANUBIA|9|motivo"))       # es del centro, no del firmware
        self.assertFalse(mesh.is_error("wisun socket_write 3 x 1234 error_en_texto\n> "))   # eco


class Cola(ConBase):
    """Estados pending -> sent -> synced / failed / rejected y reintentos."""

    def test_espera_creciente_con_tope(self):
        self.assertEqual([mesh.backoff_minutes(a) for a in range(0, 8)], [1, 1, 2, 4, 8, 10, 10, 10])

    def test_ok_del_centro_confirma_el_reporte(self):
        apoyo.insertar(self.ruta, id="NUBIA-000021", sync_state="sent", sync_attempts=1)
        mesh.handle_incoming("OK|LANUBIA|21|CR-0022")
        f = self.fila("NUBIA-000021")
        self.assertEqual((f["sync_state"], f["remote_id"]), ("synced", "CR-0022"))
        self.assertIsNotNone(f["confirmed_at"])
        self.assertEqual(mesh.pending_count(), 0)

    def test_err_del_centro_rechaza_sin_reintentar(self):
        apoyo.insertar(self.ruta, id="NUBIA-000009", sync_state="sent", sync_attempts=1)
        mesh.handle_incoming("ERR|LANUBIA|9|formato")
        f = self.fila("NUBIA-000009")
        self.assertEqual(f["sync_state"], "rejected")
        self.assertIsNone(f["sync_after"])
        self.assertIsNone(mesh.next_due(False))

    def test_un_reporte_confirmado_no_cambia_con_un_err_tardio(self):
        apoyo.insertar(self.ruta, id="NUBIA-000005", sync_state="sent", sync_attempts=2)
        mesh.handle_incoming("OK|LANUBIA|5|CR-0004")
        mesh.handle_incoming("ERR|LANUBIA|5|tarde")
        self.assertEqual(self.fila("NUBIA-000005")["sync_state"], "synced")

    def test_envio_agenda_el_reintento(self):
        apoyo.insertar(self.ruta, id="NUBIA-000001")
        self.assertEqual(mesh.mark_sent("NUBIA-000001"), 1)
        self.assertEqual(mesh.mark_sent("NUBIA-000001"), 2)
        f = self.fila("NUBIA-000001")
        self.assertEqual(f["sync_state"], "sent")
        espera = datetime.fromisoformat(f["sync_after"]) - datetime.now(timezone.utc)
        self.assertGreater(espera.total_seconds(), 60)          # 2.º intento -> 2 min

    def test_falla_agenda_reintento_y_nunca_se_abandona(self):
        apoyo.insertar(self.ruta, id="NUBIA-000001", sync_attempts=mesh.MAX_ATTEMPTS + 5)
        mesh.mark_failed("NUBIA-000001", "sin socket")
        f = self.fila("NUBIA-000001")
        self.assertEqual(f["sync_state"], "failed")
        self.assertIsNotNone(f["sync_after"])
        self.assertEqual(mesh.pending_count(), 1)

    def test_nuevos_y_reintentos_se_alternan(self):
        apoyo.insertar(self.ruta, id="NUBIA-000001", created_at="2026-12-05T10:00:00+00:00",
                       sync_state="failed", sync_attempts=3, sync_after="2000-01-01T00:00:00+00:00")
        apoyo.insertar(self.ruta, id="NUBIA-000002", created_at="2026-12-05T11:00:00+00:00")
        estado = {}
        self.assertEqual(mesh.pick_next(estado)["id"], "NUBIA-000002")   # primero el nuevo
        self.assertEqual(estado["turn"], "retry")
        self.assertEqual(mesh.pick_next(estado)["id"], "NUBIA-000001")   # luego el reintento

    def test_respuesta_de_un_turno_desconocido_se_ignora(self):
        apoyo.insertar(self.ruta, id="NUBIA-000001", sync_state="sent")
        mesh.handle_incoming("OK|LANUBIA|77|CR-0077")
        self.assertEqual(self.fila("NUBIA-000001")["sync_state"], "sent")


if __name__ == "__main__":
    unittest.main()
