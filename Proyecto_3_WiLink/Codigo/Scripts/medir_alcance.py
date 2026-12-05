#!/usr/bin/env python3
"""Prueba de alcance Wi-SUN: registra cada pocos segundos el ping y la señal de UN nodo,
y guarda todo en un CSV. Mientras caminas, escribe la distancia (o una nota) y Enter:
queda marcada en el archivo con la hora.

Uso (en el PC, con cpcd y wsbrd corriendo):
    sudo python3 Codigo/Scripts/medir_alcance.py                       # nodo d0df
    sudo python3 Codigo/Scripts/medir_alcance.py fd12:3456::4e97:a1ff:fe68:d0de
Ctrl+C para terminar (al final muestra un resumen por cada marca).
"""

import csv
import datetime
import json
import os
import subprocess
import sys
import threading
import time

NODO = sys.argv[1] if len(sys.argv) > 1 else "fd12:3456::4e97:a1ff:fe68:d0df"
CADA_SEG = 2
CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mediciones")
BUS = ["busctl", "--system", "--json=short", "get-property", "com.silabs.Wisun.BorderRouter",
       "/com/silabs/Wisun/BorderRouter", "com.silabs.Wisun.BorderRouter", "Nodes"]

marca_actual = "inicio"
cerrojo = threading.Lock()


def iid(ip):
    """Últimos 8 bytes de la IPv6 → MAC del nodo (invirtiendo el bit 0x02)."""
    grupos = ip.split("::")[-1].split(":")
    b = bytes.fromhex("".join(g.zfill(4) for g in grupos))
    return bytes([b[0] ^ 0x02]) + b[1:]


MAC = iid(NODO)


def senal():
    """(rsl, rsl_adv) del nodo según wsbrd. rsl = cómo oye el CENTRO al nodo; rsl_adv = cómo oye el nodo al centro."""
    try:
        r = subprocess.run(BUS, capture_output=True, text=True, timeout=5)
        for mac, p in json.loads(r.stdout)["data"]:
            if bytes(mac) == MAC:
                v = lambda k: p.get(k, {}).get("data")
                return v("rsl"), v("rsl_adv")
    except Exception:
        pass
    return None, None


def ping():
    r = subprocess.run(["ping", "-6", "-c", "1", "-W", "3", NODO], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    for parte in r.stdout.split():
        if parte.startswith("time="):
            return float(parte[5:])
    return 0.0


def leer_marcas():
    global marca_actual
    for linea in sys.stdin:
        texto = linea.strip()
        if texto:
            with cerrojo:
                marca_actual = texto
            print(f"   ✏️  Marca: {texto}")


def main():
    os.makedirs(CARPETA, exist_ok=True)
    nombre = os.path.join(CARPETA, "alcance_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv")
    print(f"Nodo: {NODO}\nArchivo: {nombre}\nEscribe la distancia o una nota + Enter para marcarla. Ctrl+C para terminar.\n")
    threading.Thread(target=leer_marcas, daemon=True).start()
    filas = []
    with open(nombre, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["hora", "marca", "ping_ms", "rsl_centro_oye_nodo_dbm", "rsl_nodo_oye_centro_dbm"])
        try:
            while True:
                t0 = time.time()
                ms = ping()
                rsl, rsl_adv = senal()
                with cerrojo:
                    m = marca_actual
                hora = time.strftime("%H:%M:%S")
                w.writerow([hora, m, "" if ms is None else round(ms), rsl if rsl is not None else "",
                            rsl_adv if rsl_adv is not None else ""])
                f.flush()
                filas.append((m, ms, rsl))
                ultimos = [x[1] for x in filas[-20:]]
                perdida = 100 * sum(1 for x in ultimos if x is None) / len(ultimos)
                print(f"{hora}  [{m}]  ping {'NO responde' if ms is None else f'{ms:.0f} ms':<12}"
                      f"  señal {('—' if rsl is None else f'{rsl} dBm'):<8}  pérdida (últimos 20): {perdida:.0f} %")
                time.sleep(max(0, CADA_SEG - (time.time() - t0)))
        except KeyboardInterrupt:
            pass
    print("\n=== Resumen por marca ===")
    print(f"{'Marca':<20} {'muestras':>8} {'pérdida':>8} {'ping prom.':>11} {'señal prom.':>12}")
    for m in dict.fromkeys(x[0] for x in filas):
        g = [x for x in filas if x[0] == m]
        ok = [x[1] for x in g if x[1] is not None]
        s = [x[2] for x in g if x[2] is not None]
        print(f"{m:<20} {len(g):>8} {100 * (len(g) - len(ok)) / len(g):>7.0f}% "
              f"{(f'{sum(ok)/len(ok):.0f} ms' if ok else '—'):>11} {(f'{sum(s)/len(s):.0f} dBm' if s else '—'):>12}")
    print(f"\nDatos guardados en: {nombre}")


if __name__ == "__main__":
    main()
