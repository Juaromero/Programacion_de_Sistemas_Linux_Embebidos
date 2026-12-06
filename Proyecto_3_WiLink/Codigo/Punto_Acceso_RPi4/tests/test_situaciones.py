"""Pruebas unitarias de situaciones.py (tabla organismo -> situación -> código Tn).

Ejecutar desde Punto_Acceso_RPi4:
    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import apoyo  # noqa: E402,F401  (prepara rutas y entorno)

from situaciones import ORGS, SITUACION_INDEX, SITUACIONES  # noqa: E402

CODIGOS_DEL_PORTAL = {"T1", "T2", "T3", "T4", "T6", "T7"}   # T5 (búsqueda) no está en el portal


class Tabla(unittest.TestCase):
    def test_tres_organismos(self):
        self.assertEqual(set(ORGS), {"bomberos", "salud", "policia"})
        self.assertEqual(set(SITUACIONES), set(ORGS))

    def test_todo_codigo_es_valido(self):
        for org, items in SITUACIONES.items():
            for code, nombre, tn in items:
                with self.subTest(org=org, code=code):
                    self.assertIn(tn, CODIGOS_DEL_PORTAL)
                    self.assertTrue(nombre.strip())
        for org, data in ORGS.items():
            self.assertIn(data["tn_defecto"], CODIGOS_DEL_PORTAL, org)

    def test_codigos_unicos_por_organismo(self):
        for org, items in SITUACIONES.items():
            codes = [c for c, _, _ in items]
            self.assertEqual(len(codes), len(set(codes)), org)

    def test_policia_sale_como_t7(self):
        """Tarea T7 (2026-12-05): toda situación de Policía y su valor por defecto -> T7."""
        self.assertEqual(ORGS["policia"]["tn_defecto"], "T7")
        for code, _, tn in SITUACIONES["policia"]:
            self.assertEqual(tn, "T7", code)

    def test_inundacion_sale_como_t2(self):
        self.assertEqual(SITUACION_INDEX["bomberos"]["inundacion"], ("Inundacion", "T2"))

    def test_salud_sale_como_t1(self):
        for code, _, tn in SITUACIONES["salud"]:
            self.assertEqual(tn, "T1", code)

    def test_indice_coincide_con_la_lista(self):
        for org, items in SITUACIONES.items():
            self.assertEqual(len(SITUACION_INDEX[org]), len(items))
            for code, nombre, tn in items:
                self.assertEqual(SITUACION_INDEX[org][code], (nombre, tn))


@unittest.skipUnless(os.path.isfile(os.path.join(apoyo.CENTRO_DIR, "formato.py")), "no está el código del centro")
class CoherenciaConElCentro(unittest.TestCase):
    """Cada código que puede mandar el portal existe en el centro (contrato, Documento 3)."""

    def test_el_centro_conoce_todos_los_codigos(self):
        sys.path.insert(0, apoyo.CENTRO_DIR)
        try:
            import formato
        finally:
            sys.path.remove(apoyo.CENTRO_DIR)
        usados = {tn for items in SITUACIONES.values() for _, _, tn in items}
        usados |= {d["tn_defecto"] for d in ORGS.values()}
        self.assertLessEqual(usados, set(formato.SITUACIONES))
        self.assertEqual(formato.SITUACIONES["T7"][0], "P")


if __name__ == "__main__":
    unittest.main()
