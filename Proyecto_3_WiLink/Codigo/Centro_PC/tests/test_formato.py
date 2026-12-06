"""Pruebas unitarias de formato.py (UT-SW-07): cómo el centro interpreta cada mensaje.

Ejecutar desde Centro_PC:
    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import formato  # noqa: E402
from formato import MensajeInvalido, interpretar  # noqa: E402


def rep(texto: str):
    return interpretar(texto.encode("utf-8"))


class FormatoBarras(unittest.TestCase):
    """PUNTO|turno|Tn|Cn|Sn|nombre|referencia|detalle (REQ WL-SUB-C01, WL-SUB-C02)."""

    def test_reporte_completo_de_un_punto_conocido(self):
        r = rep("ENEA|20|T1|C2|S1|Carlos_Gomez|Frente_a_la_iglesia|Persona_herida")
        self.assertEqual(r["formato"], "barras")
        self.assertEqual((r["punto"], r["numero"], r["tipo"]), ("ENEA", 20, "S"))
        self.assertEqual(r["situacion"], "Personas heridas / atención médica")
        self.assertEqual(r["cantidad"], "2 a 5 personas")
        self.assertEqual(r["sector"], "Aquí mismo en el Parque de La Enea")
        self.assertEqual(r["nombre"], "Carlos Gomez")
        self.assertEqual(r["detalle"], "Persona herida")
        self.assertEqual(r["ubicacion"], "Aquí mismo en el Parque de La Enea — Frente a la iglesia")
        self.assertEqual(r["prioridad"], 1)

    def test_mensaje_real_del_punto_lanubia_t7(self):
        """El mensaje que manda la Pi para Policía / "Robo en curso" (tarea T7)."""
        r = rep("LANUBIA|21|T7|C0|Bloque_H|Juan||Robo_en_curso:_Prueba_T7")
        self.assertEqual(r["tipo"], "P")
        self.assertEqual(r["situacion"], "Seguridad / Policía")
        self.assertEqual(r["nombre_tipo"], "Seguridad")
        self.assertEqual(r["prioridad"], 2)
        self.assertEqual(r["sector"], "Bloque H")           # sector libre: '_' -> espacio
        self.assertEqual(r["cantidad"], "")                 # C0: sin dato, no se muestra
        self.assertEqual(r["referencia"], "")
        self.assertTrue(r["detalle"].startswith("Robo en curso:"))

    def test_cada_codigo_t_tiene_su_tipo(self):
        esperado = {"T1": "S", "T2": "R", "T3": "F", "T4": "I", "T5": "R", "T6": "O", "T7": "P"}
        for t, tipo in esperado.items():
            with self.subTest(t=t):
                self.assertEqual(rep(f"LANUBIA|1|{t}|C0|X|Ana")["tipo"], tipo)

    def test_referencia_y_detalle_son_opcionales(self):
        r = rep("LANUBIA|3|T2|C1|Bloque_Y|Ana")
        self.assertEqual((r["referencia"], r["detalle"]), ("", ""))
        self.assertEqual(r["ubicacion"], "Bloque Y")

    def test_detalle_con_barras_no_se_pierde(self):
        r = rep("LANUBIA|4|T6|C0|X|Ana|ref|parte_1|parte_2")
        self.assertEqual(r["detalle"], "parte 1|parte 2")

    def test_minusculas_en_codigos(self):
        r = rep("lanubia|5|t3|c1|X|Ana")
        self.assertEqual((r["punto"], r["tipo"]), ("LANUBIA", "F"))

    def test_campos_largos_se_recortan(self):
        r = rep("LANUBIA|6|T6|C0|X|" + "N" * 50 + "|ref|" + "D" * 150)
        self.assertEqual(len(r["nombre"]), formato.LIMITES["nombre"])
        self.assertEqual(len(r["detalle"]), formato.LIMITES["detalle"])


class Prioridad(unittest.TestCase):
    """C3/C4 suben un nivel de prioridad, nunca por encima de 1 (UT-SW-04)."""

    def test_muchas_personas_sube_un_nivel(self):
        self.assertEqual(rep("LANUBIA|1|T6|C2|X|Ana")["prioridad"], 3)
        self.assertEqual(rep("LANUBIA|1|T6|C3|X|Ana")["prioridad"], 2)
        self.assertEqual(rep("LANUBIA|1|T7|C4|X|Ana")["prioridad"], 1)

    def test_nunca_por_encima_de_1(self):
        self.assertEqual(rep("LANUBIA|1|T1|C4|X|Ana")["prioridad"], 1)


class FormatoPuntoYComa(unittest.TestCase):
    """tipo;punto;turno;ubicacion;nombre."""

    def test_valido(self):
        r = rep("S;LaNubia;20;ENA;Prueba_Unica")
        self.assertEqual(r["formato"], "punto_y_coma")
        self.assertEqual((r["tipo"], r["numero"], r["ubicacion"], r["nombre"]), ("S", 20, "ENA", "Prueba Unica"))

    def test_a_salvo(self):
        self.assertEqual(rep("B;LaNubia;2;Bloque_H;Ana")["tipo"], formato.TIPO_A_SALVO)

    def test_tipo_desconocido(self):
        with self.assertRaises(MensajeInvalido) as e:
            rep("X;LaNubia;20;ENA;Ana")
        self.assertEqual((e.exception.punto, e.exception.turno), ("LaNubia", 20))

    def test_falta_ubicacion(self):
        with self.assertRaises(MensajeInvalido):
            rep("S;LaNubia;20;;Ana")

    def test_numero_de_campos(self):
        with self.assertRaises(MensajeInvalido):
            rep("S;LaNubia;20;ENA")


class MensajesInvalidos(unittest.TestCase):
    """Lo que tiene forma de reporte pero está mal recibe ERR si se sabe punto y turno (RB-04)."""

    def test_situacion_desconocida(self):
        with self.assertRaises(MensajeInvalido) as e:
            rep("LANUBIA|9|T9|C0|X|Ana")
        self.assertEqual((e.exception.punto, e.exception.turno), ("LANUBIA", 9))

    def test_cantidad_desconocida(self):
        with self.assertRaises(MensajeInvalido):
            rep("LANUBIA|9|T1|C9|X|Ana")

    def test_falta_el_nombre(self):
        with self.assertRaises(MensajeInvalido):
            rep("LANUBIA|9|T1|C0|X|")

    def test_pocos_campos(self):
        with self.assertRaises(MensajeInvalido) as e:
            rep("LANUBIA|abc")
        self.assertIsNone(e.exception.turno)

    def test_turno_no_numerico_o_negativo(self):
        for turno in ("abc", "-1", ""):
            with self.subTest(turno=turno), self.assertRaises(MensajeInvalido) as e:
                rep(f"LANUBIA|{turno}|T1|C0|X|Ana")
            self.assertIsNone(e.exception.turno)

    def test_punto_con_caracteres_no_permitidos(self):
        with self.assertRaises(MensajeInvalido):
            rep("LA NUBIA!|1|T1|C0|X|Ana")

    def test_mensaje_demasiado_largo(self):
        with self.assertRaises(MensajeInvalido):
            interpretar(b"LANUBIA|1|T1|C0|X|Ana|r|" + b"x" * 300)

    def test_texto_libre_no_es_reporte(self):
        self.assertIsNone(rep("Hola_centro"))
        self.assertIsNone(rep(""))

    def test_binario_no_revienta(self):
        """Basura binaria: o es mensaje libre (None) o MensajeInvalido; nunca otra excepción."""
        for datos in (bytes(range(0, 59)), bytes(range(0, 120)), b"\xff\xfe\x00|\x80;"):
            with self.subTest(datos=datos[:8]):
                try:
                    interpretar(datos)
                except MensajeInvalido:
                    pass


class Respuestas(unittest.TestCase):
    """Respuestas que el centro devuelve al punto (REQ WL-SUB-C03)."""

    def test_radicados(self):
        self.assertEqual(formato.radicado("reportes", 22), "CR-0022")
        self.assertEqual(formato.radicado("a_salvo", 3), "AS-0003")

    def test_respuesta_ok_usa_el_separador_del_mensaje(self):
        self.assertEqual(formato.respuesta_ok(rep("LANUBIA|21|T7|C0|X|Ana"), "CR-0022"), b"OK|LANUBIA|21|CR-0022")
        self.assertEqual(formato.respuesta_ok(rep("S;LaNubia;20;ENA;Ana"), "CR-0001"), b"OK;LaNubia;20;CR-0001")

    def test_respuesta_error_no_rompe_el_formato(self):
        e = MensajeInvalido("motivo|con|barras", "LANUBIA", 9, "|")
        self.assertEqual(formato.respuesta_error(e), b"ERR|LANUBIA|9|motivo con barras")

    def test_sin_turno_no_se_responde(self):
        self.assertIsNone(formato.respuesta_error(MensajeInvalido("x", "LANUBIA", None)))
        self.assertIsNone(formato.respuesta_error(MensajeInvalido("x", "", 3)))


if __name__ == "__main__":
    unittest.main()
