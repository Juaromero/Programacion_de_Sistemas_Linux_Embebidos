"""Pruebas de centro.estado_general: lo que recibe el panel.

Usa una base temporal; la base real (reportes.db) no se toca.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import almacen  # noqa: E402
import centro  # noqa: E402
import formato  # noqa: E402

ORIGEN = "fd12:3456::4e97:a1ff:fe68:d0de"


class ReportesDePrueba(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.con = almacen.abrir(os.path.join(self.dir.name, "t.db"))

    def tearDown(self):
        self.con.close()
        self.dir.cleanup()

    def llega(self, texto):
        return almacen.guardar_reporte(self.con, formato.interpretar(texto.encode()), ORIGEN)

    def test_es_prueba(self):
        for p in ("PRUEBA", "prueba", "PRUEBA_PI", "Prueba-2"):
            self.assertTrue(formato.es_prueba(p), p)
        for p in ("LANUBIA", "ENEA", "APRUEBA"):
            self.assertFalse(formato.es_prueba(p), p)

    def test_prueba_va_aparte(self):
        self.llega("LANUBIA|1|T1|C0|Bloque_H|Ana||Herida")
        self.llega("PRUEBA|901|T7|C0|Prueba|Claude||Prueba_T7")
        self.llega("prueba_pi|5|T2|C0|X|Y||Z")
        e = centro.estado_general(self.con)
        self.assertEqual([r["punto"] for r in e["sin_ver"]], ["LANUBIA"])
        self.assertEqual(sorted(r["punto"] for r in e["pruebas"]), ["PRUEBA", "PRUEBA_PI"])
        self.assertTrue(all(r["radicado"].startswith("CR-") for r in e["pruebas"]))

    def test_prueba_no_genera_faltantes(self):
        self.llega("LANUBIA|1|T1|C0|Bloque_H|Ana||Herida")
        self.llega("LANUBIA|2|T1|C0|Bloque_H|Ana||Herida_2")
        self.llega("PRUEBA|1|T6|C0|X|Y||Z")
        self.llega("PRUEBA|900|T6|C0|X|Y||Z")       # salto enorme: no debe avisar
        self.assertEqual(centro.estado_general(self.con)["faltantes"], {})

    def test_vistos_sin_pruebas(self):
        _, n_real, _, _ = self.llega("LANUBIA|1|T1|C0|Bloque_H|Ana||Herida")
        _, n_prueba, _, _ = self.llega("PRUEBA|1|T6|C0|X|Y||Z")
        almacen.cambiar_estado(self.con, n_real, "visto")
        almacen.cambiar_estado(self.con, n_prueba, "visto")
        e = centro.estado_general(self.con)
        self.assertEqual([r["n"] for r in e["vistos"]], [n_real])
        self.assertEqual(e["vistos_24h"], 1)


if __name__ == "__main__":
    unittest.main()
