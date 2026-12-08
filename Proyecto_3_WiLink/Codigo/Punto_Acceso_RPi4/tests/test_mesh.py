"""Pruebas unitarias de mesh.py (gt-mesh): mensaje del contrato, respuestas del centro y cola.

No abre el puerto serie ni habla con el radio: solo prueba las funciones puras y la cola
SQLite sobre una base temporal.
"""

import os
import sqlite3
import sys
import unittest
from datetime import datetime, timedelta, timezone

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
        self.assertEqual([mesh.backoff_minutes(a) for a in range(0, 8)], [1, 1, 2, 2, 2, 2, 2, 2])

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


class ConsolaFalsa:
    """Consola del radio de mentira: responde `wisun get wisun` con el estado
    que se le indique y anota cada orden recibida."""

    def __init__(self, estado="Configure Routing (4)"):
        self.estado = estado
        self.ordenes = []

    def command(self, cmd, quiet=0.35, total=4.0):
        self.ordenes.append(cmd)
        if cmd == "wisun get wisun":
            return f"wisun get wisun\njoin_state = {self.estado}\n> "
        if cmd == "wisun disconnect":
            return "wisun disconnect\n[Disconnecting]\n> "
        if cmd == "wisun join_fan11":
            return 'wisun join_fan11\n[Connecting to "WILINK"]\n> '
        return f"{cmd}\n> "


MIN = 60.0


class Vigilante(ConBase):
    """Fallas F4/F9: el radio pegado a un padre caido o atascado en la union.
    La Pi lo saca de la red y lo vuelve a unir."""

    def setUp(self):
        super().setUp()
        mesh.LINK_EVENTS["ok"] = None
        mesh.WATCHDOG_ENABLED = True
        mesh.WATCHDOG_PAUSE_S = 0
        mesh.STATUS["rejoins"] = 0
        self.estado = {}

    def ver(self, join, t):
        mesh.watchdog_observe(self.estado, join, t)
        return mesh.watchdog_reason(self.estado, join, t)

    def test_atascado_en_la_union_se_reune_a_los_8_min(self):
        self.assertIsNone(self.ver("Configure Routing", 1000))
        self.assertIsNone(self.ver("Configure Routing", 1000 + 7.9 * MIN))
        motivo = self.ver("Configure Routing", 1000 + 8 * MIN)
        self.assertIn("Configure Routing", motivo)

    def test_si_llega_a_operational_la_cuenta_vuelve_a_cero(self):
        self.ver("Acquire PAN Config", 0)
        self.ver("Operational", 5 * MIN)
        self.ver("Configure Routing", 6 * MIN)
        self.assertIsNone(self.ver("Configure Routing", 13 * MIN))      # 7 min, no 13
        self.assertIsNotNone(self.ver("Configure Routing", 14 * MIN))

    def test_operational_sin_ok_del_centro_se_reune_a_los_8_min(self):
        """F4: el radio dice Operational pero su padre esta caido."""
        self.ver("Operational", 0)
        mesh.watchdog_sent(self.estado, 0)
        self.assertIsNone(self.ver("Operational", 7.9 * MIN))
        self.assertIn("sin ningun OK", self.ver("Operational", 8 * MIN))

    def test_un_ok_del_centro_detiene_la_cuenta(self):
        self.ver("Operational", 0)
        mesh.watchdog_sent(self.estado, 0)
        mesh.LINK_EVENTS["ok"] = 5 * MIN
        self.assertIsNone(self.ver("Operational", 9 * MIN))

    def test_un_err_del_centro_tambien_prueba_la_ruta(self):
        apoyo.insertar(self.ruta, id="NUBIA-000009", sync_state="sent", sync_attempts=1)
        self.ver("Operational", 0)
        mesh.watchdog_sent(self.estado, 0)
        mesh.handle_incoming("ERR|LANUBIA|9|formato")
        self.assertIsNone(self.ver("Operational", 1e9))

    def test_sin_nada_que_entregar_no_hay_alarma(self):
        self.ver("Operational", 0)
        self.assertIsNone(self.ver("Operational", 60 * MIN))
        mesh.watchdog_sent(self.estado, 0)
        mesh.watchdog_idle(self.estado)
        self.assertIsNone(self.ver("Operational", 60 * MIN))

    def test_consola_muda_no_provoca_reunion(self):
        """Sin respuesta de la consola no se sabe nada del radio."""
        self.ver(None, 0)
        mesh.watchdog_sent(self.estado, 0)
        self.assertIsNone(self.ver(None, 60 * MIN))

    def test_apagado_por_configuracion(self):
        mesh.WATCHDOG_ENABLED = False
        self.ver("Configure Routing", 0)
        self.assertIsNone(self.ver("Configure Routing", 60 * MIN))

    def test_pasos_1_y_2_esperan_20_min(self):
        mesh.watchdog_observe(self.estado, "Authenticate", 0)
        self.assertIsNone(mesh.watchdog_reason(self.estado, "Authenticate", 19 * MIN, "2"))
        self.assertIsNotNone(mesh.watchdog_reason(self.estado, "Authenticate", 20 * MIN, "2"))
        self.assertIsNotNone(mesh.watchdog_reason(self.estado, "Configure Routing", 8 * MIN, "4"))

    def test_espera_entre_reintentos_configurable(self):
        os.environ["GT_MESH_BACKOFF_MINUTES"] = "1,3,5"
        try:
            self.assertEqual(mesh._backoff_from_env(), (1, 3, 5))
            os.environ["GT_MESH_BACKOFF_MINUTES"] = "basura"
            self.assertEqual(mesh._backoff_from_env(), (1, 2))
        finally:
            del os.environ["GT_MESH_BACKOFF_MINUTES"]

    def test_reunir_envia_disconnect_y_join_fan11(self):
        consola = ConsolaFalsa()
        self.estado["socket"] = None
        mesh.rejoin(consola, self.estado, "prueba", 100.0)
        self.assertEqual(consola.ordenes, ["wisun disconnect", "wisun join_fan11"])
        self.assertEqual(mesh.STATUS["rejoins"], 1)
        self.assertEqual(mesh.STATUS["last_rejoin_reason"], "prueba")
        self.assertEqual(self.estado["last_rejoin"], 100.0)

    def test_espera_entre_reuniones_crece_hasta_40_min_y_un_ok_la_reinicia(self):
        consola = ConsolaFalsa()
        t, momentos = 0.0, []
        self.ver("Configure Routing", t)
        while t < 200 * MIN:
            t += MIN
            if self.ver("Configure Routing", t):
                mesh.rejoin(consola, self.estado, "atascado", t)
                momentos.append(t / MIN)
        esperas = [b - a for a, b in zip(momentos, momentos[1:])]
        self.assertEqual(momentos[0], 8)
        self.assertEqual(esperas[:4], [10, 20, 40, 40])
        # Llega un OK: la espera vuelve a 10 min.
        mesh.LINK_EVENTS["ok"] = t
        self.ver("Operational", t)
        self.assertEqual(self.estado["gap_min"], mesh.WATCHDOG_GAP_MIN)
        self.assertFalse(self.estado["rejoined_without_ok"])

    def test_run_once_reune_al_radio_atascado(self):
        consola = ConsolaFalsa("Configure Routing (4)")
        reloj = [0.0]
        original = mesh.time.monotonic
        mesh.time.monotonic = lambda: reloj[0]
        try:
            mesh.run_once(consola, self.estado)
            reloj[0] = 9 * MIN
            mesh.run_once(consola, self.estado)
        finally:
            mesh.time.monotonic = original
        self.assertEqual(
            consola.ordenes,
            ["wisun get wisun", "wisun get wisun", "wisun disconnect", "wisun join_fan11"],
        )
        self.assertEqual(mesh.STATUS["link"], "joining")


class RadioSimulado:
    """Radio + centro de mentira para escenarios completos, con reloj propio.

    - estado: paso de union que responde `wisun get wisun`.
    - ruta_ok: si False, lo que se envia se pierde (padre caido, falla F4).
    - centro_on: si False, nadie responde OK (prueba B).
    - `wisun disconnect` + `wisun join_fan11`: vuelve a Operational a los
      `tarda_union` s, por un padre que si funciona (ruta_ok=True).
    """

    def __init__(self, reloj, estado="Operational (5)"):
        self.reloj = reloj
        self.estado = estado
        self.ruta_ok = True
        self.centro_on = True
        self.tarda_union = 55
        self.vuelve_en = None
        self.reuniones = []
        self.envios = []
        self.por_responder = []
        self.entregados = {}

    def command(self, cmd, quiet=0.35, total=4.0):
        t = self.reloj[0]
        if self.vuelve_en is not None and t >= self.vuelve_en:
            self.estado, self.vuelve_en, self.ruta_ok = "Operational (5)", None, True
        if cmd == "wisun get wisun":
            out = f"wisun.join_state = {self.estado}\n> "
        elif cmd == "wisun udp_client":
            out = "[Socket created: 7]\n> "
        elif cmd.startswith("wisun socket_write"):
            payload = cmd.split(" ", 5)[5]
            turno = payload.split("|")[1]
            self.envios.append(t)
            if self.ruta_ok and self.centro_on:
                self.por_responder.append(turno)
                self.entregados.setdefault(turno, t)
            out = "> "
        elif cmd.startswith("wisun socket_read"):
            out = "".join(f"OK|LANUBIA|{n}|CR-{int(n):04d}\n" for n in self.por_responder) + "> "
            self.por_responder = []
        elif cmd == "wisun disconnect":
            self.reuniones.append(t)
            self.estado = "Disconnected (0)"
            out = "[Disconnecting]\n> "
        elif cmd == "wisun join_fan11":
            self.estado = "Acquire PAN Config (3)"
            self.vuelve_en = t + self.tarda_union
            out = '[Connecting to "WILINK"]\n> '
        else:
            out = "> "
        mesh.handle_incoming(out)
        return out


class Escenarios(ConBase):
    """El bucle de gt-mesh completo (run_once cada 5 s) contra RadioSimulado.
    Reproduce las pruebas del 8-dic-2026 y mide los tiempos."""

    BASE = datetime(2026, 12, 8, 21, 0, tzinfo=timezone.utc)

    def setUp(self):
        super().setUp()
        self.reloj = [0.0]
        self.orig = (mesh.time.monotonic, mesh.time.sleep, mesh.now_iso, mesh.retry_at)
        reloj = self.reloj

        def iso(seg):
            return (self.BASE + timedelta(seconds=seg)).isoformat(timespec="seconds")

        mesh.time.monotonic = lambda: reloj[0]
        mesh.time.sleep = lambda s: reloj.__setitem__(0, reloj[0] + s)
        mesh.now_iso = lambda: iso(reloj[0])
        mesh.retry_at = lambda a: iso(reloj[0] + mesh.backoff_minutes(a) * 60)
        mesh.LINK_EVENTS["ok"] = None
        mesh.WATCHDOG_ENABLED = True
        mesh.WATCHDOG_PAUSE_S = 3
        mesh.ACK_WAIT, mesh.ACK_POLL = 40.0, 4.0
        mesh.STATUS["rejoins"] = 0
        self.estado = {"socket": None}

    def tearDown(self):
        mesh.time.monotonic, mesh.time.sleep, mesh.now_iso, mesh.retry_at = self.orig

    def reporte(self, n):
        apoyo.insertar(self.ruta, id=f"NUBIA-{n:06d}", created_at=mesh.now_iso())

    def correr(self, radio, hasta, eventos=()):
        """Ciclos de 5 s hasta `hasta` s; eventos = [(t, funcion)]."""
        pendientes = sorted(eventos, key=lambda e: e[0])
        while self.reloj[0] < hasta:
            while pendientes and pendientes[0][0] <= self.reloj[0]:
                pendientes.pop(0)[1]()
            mesh.run_once(radio, self.estado)
            self.reloj[0] += mesh.POLL_SECONDS

    def test_prueba_b_centro_apagado(self):
        """Prueba B: nadie responde OK. A los ~8 min el vigilante reune al
        radio; cuando el centro vuelve, el reporte llega en el siguiente
        intento (antes: hasta 8 min de espera agendada)."""
        radio = RadioSimulado(self.reloj)
        self.correr(radio, 60)
        radio.centro_on = False
        self.reporte(41)
        self.correr(radio, 10 * 60)
        self.assertEqual(len(radio.reuniones), 1)
        self.assertTrue(8 * 60 <= radio.reuniones[0] - 60 <= 8.5 * 60)
        radio.centro_on = True
        vuelve = self.reloj[0]
        self.correr(radio, 20 * 60)
        self.assertIn("41", radio.entregados)
        self.assertLessEqual(radio.entregados["41"] - vuelve, 2.5 * 60)
        self.assertEqual(len(radio.reuniones), 1)
        self.assertEqual(mesh.pending_count(), 0)

    def test_prueba_a_padre_caido_y_radio_pegado(self):
        """F4 en campo: el radio sigue en Operational con el padre muerto.
        El vigilante lo reune a los ~8 min y el reporte llega ~1 min despues
        de que vuelve (sin esperar el reintento agendado)."""
        radio = RadioSimulado(self.reloj)
        self.correr(radio, 30)
        radio.ruta_ok = False
        self.reporte(40)
        self.correr(radio, 15 * 60)
        self.assertEqual(len(radio.reuniones), 1)
        reunion = radio.reuniones[0]
        self.assertLessEqual(reunion - 30, 8.6 * 60)
        operativo = reunion + 3 + radio.tarda_union
        self.assertLessEqual(radio.entregados["40"] - operativo, 15)
        self.assertEqual(mesh.pending_count(), 0)

    def test_ruta_que_vuelve_sola_entrega_en_menos_de_2_min(self):
        """Prueba A en el salon: el radio se cambia solo de padre (sin pasar
        por la union). Antes el reporte esperaba hasta 4 min mas."""
        radio = RadioSimulado(self.reloj)
        self.correr(radio, 30)
        radio.ruta_ok = False
        self.reporte(40)
        vuelve = 4 * 60
        self.correr(radio, 10 * 60, [(vuelve, lambda: setattr(radio, "ruta_ok", True))])
        self.assertLessEqual(radio.entregados["40"] - vuelve, 2 * 60 + 45)
        self.assertEqual(radio.reuniones, [])

    def test_f9_atascado_en_el_paso_4(self):
        radio = RadioSimulado(self.reloj, "Configure Routing (4)")
        radio.tarda_union = 80
        self.reporte(1)
        self.correr(radio, 12 * 60)
        self.assertEqual(len(radio.reuniones), 1)
        self.assertTrue(8 * 60 <= radio.reuniones[0] <= 8.2 * 60)
        self.assertIn("1", radio.entregados)
        self.assertLessEqual(radio.entregados["1"] - (radio.reuniones[0] + 83), 15)

    def test_primera_autenticacion_lenta_no_se_corta(self):
        """F8: lejos del centro la primera autenticacion (paso 2) tarda; el
        vigilante espera 20 min, no 8."""
        radio = RadioSimulado(self.reloj, "Authenticate (2)")
        self.correr(radio, 15 * 60)
        self.assertEqual(radio.reuniones, [])
        self.correr(radio, 21 * 60)
        self.assertEqual(len(radio.reuniones), 1)

    def test_centro_apagado_dos_horas_no_satura(self):
        """Centro apagado 2 h con 3 reportes en cola: pocas reuniones (cada
        vez mas espaciadas, tope 40 min) y envios limitados. Al volver el
        centro, todo llega."""
        radio = RadioSimulado(self.reloj)
        radio.centro_on = False
        for n in (1, 2, 3):
            self.reporte(n)
        self.correr(radio, 120 * 60)
        esperas = [b - a for a, b in zip(radio.reuniones, radio.reuniones[1:])]
        self.assertLessEqual(len(radio.reuniones), 5)
        self.assertTrue(all(e <= 41 * 60 for e in esperas))
        self.assertEqual(esperas[:2], sorted(esperas[:2]))
        # Envios por minuto: un reporte en vuelo y reintento cada 2 min.
        self.assertLessEqual(len(radio.envios) / 120, 2.0)
        radio.centro_on = True
        fin = self.reloj[0]
        self.correr(radio, fin + 5 * 60)
        self.assertEqual(sorted(radio.entregados), ["1", "2", "3"])
        self.assertEqual(mesh.pending_count(), 0)

    def test_volver_a_operational_reinicia_la_cuenta_sin_ok(self):
        """El radio sale 5 min de la red por su cuenta y vuelve: no se le
        reune en seguida por minutos que paso fuera."""
        radio = RadioSimulado(self.reloj)
        radio.centro_on = False
        self.reporte(7)
        self.correr(radio, 6 * 60)
        radio.estado = "Configure Routing (4)"
        self.correr(radio, 11 * 60)
        radio.estado = "Operational (5)"
        self.correr(radio, 13 * 60)
        self.assertEqual(radio.reuniones, [])


class EnvioTrasOk(ConBase):
    """Un OK del centro prueba que la ruta funciona: lo que esperaba su
    reintento (hasta 10 min) se envia ya."""

    def test_un_ok_adelanta_los_reintentos(self):
        futuro = "2999-01-01T00:00:00+00:00"
        apoyo.insertar(self.ruta, id="NUBIA-000001", sync_state="sent", sync_attempts=4, sync_after=futuro)
        apoyo.insertar(self.ruta, id="NUBIA-000002", sync_state="failed", sync_attempts=2, sync_after=futuro)
        apoyo.insertar(self.ruta, id="NUBIA-000003", sync_state="sent", sync_attempts=1, sync_after=futuro)
        self.assertIsNone(mesh.next_due(False))
        mesh.handle_incoming("OK|LANUBIA|3|CR-0040")
        self.assertEqual(self.fila("NUBIA-000003")["sync_state"], "synced")
        self.assertEqual(mesh.next_due(False)["id"], "NUBIA-000001")
        self.assertLessEqual(self.fila("NUBIA-000002")["sync_after"], mesh.now_iso())

    def test_no_toca_lo_cerrado(self):
        apoyo.insertar(self.ruta, id="NUBIA-000001", sync_state="rejected", sync_after=None)
        apoyo.insertar(self.ruta, id="NUBIA-000002", sync_state="sent", sync_attempts=1,
                       sync_after="2999-01-01T00:00:00+00:00")
        mesh.handle_incoming("OK|LANUBIA|2|CR-0041")
        self.assertIsNone(self.fila("NUBIA-000001")["sync_after"])


if __name__ == "__main__":
    unittest.main()
