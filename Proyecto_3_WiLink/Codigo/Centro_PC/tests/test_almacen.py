"""Pruebas unitarias de almacen.py (UT-SW-07): base de datos, duplicados, huecos y estados.

Cada prueba usa su propia base temporal; la base real (reportes.db) no se toca.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import almacen  # noqa: E402
import formato  # noqa: E402


def rep(texto: str) -> dict:
    return formato.interpretar(texto.encode("utf-8"))


class BaseTemporal(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.con = almacen.abrir(os.path.join(self.dir.name, "prueba.db"))

    def tearDown(self):
        self.con.close()
        self.dir.cleanup()

    def guardar(self, texto, origen="fd12:3456::1"):
        return almacen.guardar_reporte(self.con, rep(texto), origen)


class Duplicados(BaseTemporal):
    """Duplicado = mismo punto + turno + contenido (UT-SW-02, REQ WL-SUB-C04)."""

    def test_reporte_nuevo_recibe_radicado_1(self):
        tabla, n, dup, aviso = self.guardar("LANUBIA|1|T1|C0|X|Ana|r|herido")
        self.assertEqual((tabla, n, dup, aviso), ("reportes", 1, False, ""))

    def test_reenvio_identico_devuelve_el_mismo_radicado(self):
        _, n1, _, _ = self.guardar("LANUBIA|1|T1|C0|X|Ana|r|herido")
        _, n2, dup, _ = self.guardar("LANUBIA|1|T1|C0|X|Ana|r|herido")
        self.assertEqual(n1, n2)
        self.assertTrue(dup)
        fila = self.con.execute("SELECT recepciones FROM reportes WHERE n=?", (n1,)).fetchone()
        self.assertEqual(fila["recepciones"], 2)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM reportes").fetchone()[0], 1)

    def test_mismo_turno_con_otro_contenido_es_reporte_nuevo_con_aviso(self):
        _, n1, _, _ = self.guardar("LANUBIA|1|T1|C0|X|Ana|r|herido")
        _, n2, dup, aviso = self.guardar("LANUBIA|1|T2|C0|X|Ana|r|atrapado")
        self.assertNotEqual(n1, n2)
        self.assertFalse(dup)
        self.assertEqual(aviso, almacen.AVISO_REPETIDO)

    def test_mismo_turno_de_otro_punto_no_es_duplicado(self):
        self.guardar("LANUBIA|1|T1|C0|X|Ana")
        _, _, dup, aviso = self.guardar("ENEA|1|T1|C0|S1|Ana")
        self.assertEqual((dup, aviso), (False, ""))

    def test_a_salvo_va_a_su_propia_tabla(self):
        tabla, n, _, _ = self.guardar("B;LaNubia;1;Bloque_H;Ana")
        self.assertEqual((tabla, n), ("a_salvo", 1))
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM reportes").fetchone()[0], 0)

    def test_guarda_los_campos_del_formato_del_punto(self):
        _, n, _, _ = self.guardar("LANUBIA|21|T7|C0|Bloque_H|Juan||Robo_en_curso:_Prueba_T7")
        fila = self.con.execute("SELECT * FROM reportes WHERE n=?", (n,)).fetchone()
        self.assertEqual((fila["tipo"], fila["prioridad"], fila["estado"]), ("P", 2, "nuevo"))
        self.assertEqual(fila["situacion"], "Seguridad / Policía")
        self.assertEqual(fila["origen"], "fd12:3456::1")


class Huecos(BaseTemporal):
    """Aviso de turnos faltantes por punto (UT-SW-03)."""

    def test_sin_huecos(self):
        for t in (1, 2, 3):
            self.guardar(f"LANUBIA|{t}|T6|C0|X|Ana")
        self.assertEqual(almacen.huecos(self.con), {})

    def test_detecta_el_turno_que_falta(self):
        for t in (6, 8, 11):
            self.guardar(f"LANUBIA|{t}|T6|C0|X|Ana")
        self.assertEqual(almacen.huecos(self.con), {"LANUBIA": [7, 9, 10]})

    def test_los_puntos_se_cuentan_por_separado(self):
        self.guardar("LANUBIA|1|T6|C0|X|Ana")
        self.guardar("ENEA|3|T6|C0|S1|Ana")
        self.assertEqual(almacen.huecos(self.con), {})


class Estados(BaseTemporal):
    """Marcar como visto deja historial (IT-07, REQ WL-SUB-C06)."""

    def test_nuevo_a_visto_con_historial(self):
        _, n, _, _ = self.guardar("LANUBIA|1|T1|C0|X|Ana")
        almacen.cambiar_estado(self.con, n, "visto", por="Bomberos")
        fila = self.con.execute("SELECT estado, atendido_por FROM reportes WHERE n=?", (n,)).fetchone()
        self.assertEqual((fila["estado"], fila["atendido_por"]), ("visto", "Bomberos"))
        h = self.con.execute("SELECT estado_antes, estado_nuevo FROM historial WHERE n=?", (n,)).fetchall()
        self.assertEqual([tuple(x) for x in h], [("nuevo", "visto")])

    @unittest.expectedFailure
    def test_la_primera_nota_no_empieza_con_salto_de_linea(self):
        """DEFECTO 32 (abierto): TRIM() de SQLite solo quita espacios, así que la primera nota
        queda como '\\nenterado'. Corrección propuesta en almacen.cambiar_estado:
        TRIM(notas || char(10) || ?, char(10)). Al corregirlo, quitar @expectedFailure."""
        _, n, _, _ = self.guardar("LANUBIA|1|T1|C0|X|Ana")
        almacen.cambiar_estado(self.con, n, "visto", nota="enterado")
        fila = self.con.execute("SELECT notas FROM reportes WHERE n=?", (n,)).fetchone()
        self.assertEqual(fila["notas"], "enterado")

    def test_estado_desconocido(self):
        _, n, _, _ = self.guardar("LANUBIA|1|T1|C0|X|Ana")
        with self.assertRaises(ValueError):
            almacen.cambiar_estado(self.con, n, "borrado")

    def test_reporte_inexistente_no_deja_historial(self):
        with self.assertRaises(KeyError):
            almacen.cambiar_estado(self.con, 999, "visto")
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM historial").fetchone()[0], 0)


class MensajesLibres(BaseTemporal):
    def test_guarda_texto_y_motivo(self):
        i = almacen.guardar_libre(self.con, "Hola centro", "fd12:3456::1", nota="sin formato")
        fila = self.con.execute("SELECT * FROM mensajes_libres WHERE id=?", (i,)).fetchone()
        self.assertEqual((fila["texto"], fila["nota"]), ("Hola centro", "sin formato"))


class Persistencia(unittest.TestCase):
    def test_los_reportes_sobreviven_a_reabrir_la_base(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "prueba.db")
            con = almacen.abrir(ruta)
            almacen.guardar_reporte(con, rep("LANUBIA|1|T1|C0|X|Ana"), "::1")
            con.close()
            con = almacen.abrir(ruta)
            _, n, dup, _ = almacen.guardar_reporte(con, rep("LANUBIA|1|T1|C0|X|Ana"), "::1")
            con.close()
            self.assertEqual((n, dup), (1, True))


if __name__ == "__main__":
    unittest.main()
