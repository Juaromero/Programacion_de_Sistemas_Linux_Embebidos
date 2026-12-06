"""Pruebas unitarias de receptor.py (UT-SW-07): qué responde el centro a cada datagrama.

Se usa un transporte falso: no abre el puerto 1234 ni necesita la red Wi-SUN.
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import almacen  # noqa: E402
import receptor  # noqa: E402

PUNTO = ("fd12:3456::4e97:a1ff:fe68:d0de", 49152, 0, 0)


class TransporteFalso:
    def __init__(self):
        self.enviados = []

    def sendto(self, datos, direccion):
        self.enviados.append((datos, direccion))


class Receptor(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.con = almacen.abrir(os.path.join(self.dir.name, "prueba.db"))
        self.r = receptor.Receptor(self.con)
        self.t = TransporteFalso()
        self.r.connection_made(self.t)

    def tearDown(self):
        self.con.close()
        self.dir.cleanup()

    def llega(self, texto: bytes, direccion=PUNTO):
        antes = len(self.t.enviados)
        with contextlib.redirect_stdout(io.StringIO()):
            self.r.datagram_received(texto, direccion)
        nuevos = self.t.enviados[antes:]
        return nuevos[0][0] if nuevos else None

    def test_reporte_valido_recibe_ok_con_radicado(self):
        self.assertEqual(self.llega(b"LANUBIA|21|T7|C0|Bloque_H|Juan||Robo_en_curso:_Prueba_T7"),
                         b"OK|LANUBIA|21|CR-0001")

    def test_la_respuesta_va_a_quien_lo_envio(self):
        self.llega(b"LANUBIA|1|T1|C0|X|Ana")
        self.assertEqual(self.t.enviados[-1][1], PUNTO)

    def test_reenvio_recibe_el_mismo_radicado(self):
        a = self.llega(b"LANUBIA|5|T4|C0|X|Ana|r|via")
        b = self.llega(b"LANUBIA|5|T4|C0|X|Ana|r|via")
        self.assertEqual(a, b)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM reportes").fetchone()[0], 1)

    def test_reporte_invalido_recibe_err_y_queda_como_mensaje_libre(self):
        resp = self.llega(b"LANUBIA|9|T9|C0|X|Ana")
        self.assertTrue(resp.startswith(b"ERR|LANUBIA|9|"))
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM mensajes_libres").fetchone()[0], 1)

    def test_texto_libre_no_recibe_respuesta(self):
        self.assertIsNone(self.llega(b"Hola_centro"))
        fila = self.con.execute("SELECT texto FROM mensajes_libres").fetchone()
        self.assertEqual(fila["texto"], "Hola centro")

    def test_sin_turno_legible_no_se_responde(self):
        self.assertIsNone(self.llega(b"LANUBIA|abc"))

    def test_origen_ipv4_mapeado_se_limpia(self):
        self.llega(b"LANUBIA|1|T1|C0|X|Ana", ("::ffff:127.0.0.1", 5000, 0, 0))
        self.assertEqual(self.con.execute("SELECT origen FROM reportes").fetchone()[0], "127.0.0.1")

    def test_aviso_de_turno_faltante(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.r.datagram_received(b"LANUBIA|6|T6|C0|X|Ana", PUNTO)
            self.r.datagram_received(b"LANUBIA|8|T6|C0|X|Ana", PUNTO)
        self.assertIn("FALTAN de LANUBIA: 7", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
