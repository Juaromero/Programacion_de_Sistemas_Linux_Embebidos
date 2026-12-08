"""Prueba de extremo a extremo del vigilante: mesh.py REAL contra el simulador del radio.

Arranca `tools/mesh_sim.py` (consola del radio + centro en un PTY) y `app/mesh.py` como
procesos, con los tiempos del vigilante acortados a segundos. Mete reportes en una base
temporal y provoca las fallas del 8-dic-2026 con el archivo de control del simulador:

    parent_dead  -> F4: el radio sigue en Operational pero lo enviado se pierde
    stuck_join   -> F9: el radio no pasa del paso 4
    center_off   -> prueba B: nadie responde OK

Necesita pyserial. Tarda ~1-2 min. No toca /opt/gt ni el radio.
"""

import json
import os
import sqlite3
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import apoyo  # noqa: E402

try:
    import serial  # noqa: F401
    HAY_SERIAL = True
except ImportError:
    HAY_SERIAL = False

TOOLS = os.path.join(apoyo.APP_DIR, "..", "tools")


@unittest.skipUnless(HAY_SERIAL, "falta pyserial")
class VigilanteExtremoAExtremo(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = os.path.join(apoyo.TMP, "e2e")
        os.makedirs(cls.dir, exist_ok=True)
        cls.db = apoyo.base_nueva("e2e.db")
        cls.control = os.path.join(cls.dir, "control")
        cls.status = os.path.join(cls.dir, "mesh-status.json")
        cls.cmdlog = os.path.join(cls.dir, "cmd.log")
        open(cls.control, "w").close()
        env = dict(os.environ, GT_SIM_CONTROL=cls.control, GT_SIM_JOIN_SECONDS="3",
                   GT_SIM_DELAY="0.3", GT_SIM_LATENCY="0.02", GT_SIM_CMDLOG=cls.cmdlog)
        cls.sim = subprocess.Popen([sys.executable, os.path.join(TOOLS, "mesh_sim.py")],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, text=True)
        pty = cls.sim.stdout.readline().strip()
        env = dict(os.environ, GT_DB_PATH=cls.db, GT_MESH_PORT=pty,
                   GT_MESH_STATUS_PATH=cls.status,
                   GT_MESH_SOCKETS_PATH=os.path.join(cls.dir, "sockets.json"),
                   GT_MESH_LOCK=os.path.join(cls.dir, "lock"),
                   GT_MESH_POLL_SECONDS="0.5", GT_MESH_ACK_WAIT="2", GT_MESH_ACK_POLL="0.5",
                   # 0,15 min = 9 s sin OK o fuera de Operational; 0,1 min = 6 s entre reuniones.
                   GT_MESH_WATCHDOG_NO_ACK_MIN="0.15", GT_MESH_WATCHDOG_JOIN_MIN="0.15",
                   GT_MESH_WATCHDOG_GAP_MIN="0.1", GT_MESH_WATCHDOG_PAUSE_S="0.5")
        cls.log = open(os.path.join(cls.dir, "mesh.log"), "w")
        cls.mesh = subprocess.Popen([sys.executable, os.path.join(apoyo.APP_DIR, "mesh.py")],
                                    stdout=cls.log, stderr=subprocess.STDOUT, env=env,
                                    cwd=apoyo.APP_DIR)

    @classmethod
    def tearDownClass(cls):
        for proc in (cls.mesh, cls.sim):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        cls.log.close()
        destino = os.environ.get("WILINK_E2E_LOG")
        if destino:  # guardar el registro de mesh.py como evidencia
            with open(os.path.join(cls.dir, "mesh.log")) as src, open(destino, "w") as dst:
                dst.write(src.read())

    def setUp(self):
        self.fallas("")

    # -- ayudas ---------------------------------------------------------------

    def fallas(self, texto):
        with open(self.control, "w") as handle:
            handle.write(texto)

    def reporte(self, n, tipo="O"):
        apoyo.insertar(self.db, id=f"NUBIA-{n:06d}", tipo=tipo, description=f"e2e {n}",
                       created_at=time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()))

    def estado_de(self, n):
        con = sqlite3.connect(self.db)
        fila = con.execute("SELECT sync_state, remote_id FROM reports WHERE id=?",
                           (f"NUBIA-{n:06d}",)).fetchone()
        con.close()
        return fila

    def esperar_entrega(self, n, limite):
        inicio = time.monotonic()
        while time.monotonic() - inicio < limite:
            fila = self.estado_de(n)
            if fila and fila[0] in ("synced", "rejected"):
                return fila, time.monotonic() - inicio
            time.sleep(0.25)
        self.fail(f"NUBIA-{n:06d} no se entrego en {limite} s; estado {self.estado_de(n)}")

    def reuniones(self):
        try:
            with open(self.status) as handle:
                return json.load(handle).get("rejoins", 0)
        except (OSError, ValueError):
            return 0

    # -- escenarios (en orden: comparten el proceso) ---------------------------

    def test_1_normal_y_t7(self):
        self.reporte(1)
        self.reporte(2, tipo="P")  # T7 Policia: el centro (y el simulador) lo aceptan
        self.assertEqual(self.esperar_entrega(1, 20)[0][0], "synced")
        self.assertEqual(self.esperar_entrega(2, 20)[0][0], "synced")
        self.assertEqual(self.reuniones(), 0)

    def test_2_padre_caido_f4(self):
        antes = self.reuniones()
        self.fallas("parent_dead")
        self.reporte(3)
        fila, tardo = self.esperar_entrega(3, 40)
        self.assertEqual(fila[0], "synced")
        self.assertEqual(self.reuniones(), antes + 1)
        # 9 s sin OK + 0,5 s de pausa + 3 s de union (~13 s, mas la carga del equipo).
        # El reintento agendado seria a los 60 s: < 30 s prueba que no se espero.
        self.assertLess(tardo, 30)

    def test_3_atascado_en_la_union_f9(self):
        antes = self.reuniones()
        time.sleep(7)  # separacion minima entre reuniones (0,1 min)
        self.fallas("stuck_join")
        time.sleep(1)
        self.reporte(4)
        fila, _ = self.esperar_entrega(4, 40)
        self.assertEqual(fila[0], "synced")
        self.assertEqual(self.reuniones(), antes + 1)

    def test_4_centro_apagado_y_de_vuelta(self):
        antes = self.reuniones()
        time.sleep(7)
        self.fallas("center_off")
        self.reporte(5)
        time.sleep(14)  # el vigilante reune al radio, pero sigue sin haber OK
        self.assertGreaterEqual(self.reuniones(), antes + 1)
        self.assertEqual(self.estado_de(5)[0], "sent")
        self.fallas("")
        # Sin OK el reintento queda a 1 min; el radio ya volvio a Operational,
        # asi que el reporte sale con el siguiente reintento agendado.
        fila, _ = self.esperar_entrega(5, 75)
        self.assertEqual(fila[0], "synced")


if __name__ == "__main__":
    unittest.main()
