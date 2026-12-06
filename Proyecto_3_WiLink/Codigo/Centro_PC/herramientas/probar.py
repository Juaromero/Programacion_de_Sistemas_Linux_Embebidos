#!/usr/bin/env python3
"""Envía mensajes de prueba al centro, como si vinieran de un Punto de Encuentro, y muestra la respuesta.

Uso:
    python3 probar.py                          # al centro en esta misma máquina
    python3 probar.py --a fd12:3456::b635:22ff:fe98:2361   # a la IPv6 del centro en tun0

OJO: lo que se envía al puerto 1234 del centro real se guarda como reporte real.
"""

import argparse
import os
import sys

# Usa los módulos y la base de Centro_PC, la carpeta de arriba.
CENTRO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CENTRO)
import socket
import time

PRUEBAS = [
    ("Punto: heridos, 2 a 5 personas",        "ENEA|1|T1|C2|S1|Carlos Gomez|Frente a la iglesia|Persona herida en el bloque H"),
    ("Punto: atrapados, más de 15 (sube prioridad)", "ENEA|2|T2|C4|S3|Seb Ruiz|Edificio azul|Varias familias"),
    ("Punto: incendio, detalle cortado",       "ENEA|3|T3|C1|S2|Ana Gomez|Panaderia|Huele a gas fuer"),
    ("Punto: daño estructural, sin detalle",   "ENEA|4|T4|C3|S4|Luis Rojas|Puente"),
    ("Punto: búsqueda de persona",             "ENEA|5|T5|C1|S5|Marta Diaz||Nino de 8 anos, camiseta roja"),
    ("Punto: agua / albergue",                 "ENEA|6|T6|C3|S1|Jose Perez|Cancha|Necesitamos agua"),
    ("Punto: REENVÍO del turno 1 (duplicado)", "ENEA|1|T1|C2|S1|Carlos Gomez|Frente a la iglesia|Persona herida en el bloque H"),
    ("Punto: salta al 8 (falta el 7)",         "ENEA|8|T1|C1|S1|Pedro Diaz|Tienda|Desmayo"),
    ("Punto: con error (T9 no existe)",        "ENEA|9|T9|C1|S1|Nadie|x|y"),
    ("Formato corto con ;",                    "S;LaNubia;20;ENA;Prueba_Unica"),
    ("Mensaje libre",                          "HOLA CENTRO DESDE AP LA ENEA"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="::1", help="IPv6 del centro (por defecto esta máquina)")
    ap.add_argument("--puerto", type=int, default=1234)
    args = ap.parse_args()
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    s.settimeout(2)
    for desc, msg in PRUEBAS:
        s.sendto(msg.encode(), (args.a, args.puerto))
        try:
            resp = s.recvfrom(256)[0].decode()
        except socket.timeout:
            resp = "(sin respuesta)"
        print(f"→ {desc:<46} ← {resp}")
        time.sleep(0.3)


if __name__ == "__main__":
    main()
