#!/usr/bin/env python3
"""Muestra en la terminal lo que hay guardado en el centro (la base real, solo lectura de datos).

Uso:
    python3 ver.py                 # emergencias activas, a salvo, faltantes y mensajes
    python3 ver.py --todos         # incluye reportes cerrados
    python3 ver.py --db otra.db
"""

import argparse
import os
import sys

# Usa los módulos y la base de Centro_PC, la carpeta de arriba.
CENTRO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CENTRO)
import time

import almacen
import formato

ICONO = {1: "🔴", 2: "🟠", 3: "🟡", 4: "🟢"}


def hace(t):
    s = int(time.time() - t)
    return f"{s}s" if s < 60 else f"{s // 60}min" if s < 3600 else f"{s // 3600}h{(s % 3600) // 60:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(CENTRO, "reportes.db"))
    ap.add_argument("--todos", action="store_true", help="incluir reportes atendidos o descartados")
    args = ap.parse_args()
    con = almacen.abrir(args.db)

    filtro = "" if args.todos else f"WHERE estado NOT IN {almacen.CERRADOS}"
    filas = con.execute(f"SELECT * FROM reportes {filtro} ORDER BY prioridad, recibido_en").fetchall()
    print(f"=== EMERGENCIAS {'(todas)' if args.todos else 'ACTIVAS'}: {len(filas)} ===")
    for r in filas:
        tipo = r["situacion"] or formato.TIPOS[r["tipo"]][0]
        if r["cantidad"]:
            tipo += f" ({r['cantidad']})"
        rep = f" (recibido {r['recepciones']}x)" if r["recepciones"] > 1 else ""
        rep += "  ⚠️ número repetido" if r["aviso"] else ""
        print(f"{ICONO[r['prioridad']]} {formato.radicado('reportes', r['n'])} {tipo:<45} {r['ubicacion']:<30} {r['nombre'] or '-':<22}"
              f" {r['estado']:<11} hace {hace(r['recibido_en']):<7} [{r['punto']} #{r['numero']}]{rep}")

    salvos = con.execute("SELECT * FROM a_salvo ORDER BY recibido_en DESC").fetchall()
    print(f"\n=== PERSONAS A SALVO: {len(salvos)} ===")
    for r in salvos:
        print(f"🟢 {r['nombre'] or '(sin nombre)':<25} {r['ubicacion']:<30} hace {hace(r['recibido_en']):<7} [{r['punto']}]")

    faltan = almacen.huecos(con)
    print(f"\n=== REPORTES FALTANTES: {sum(map(len, faltan.values()))} ===")
    for punto, nums in faltan.items():
        print(f"❓ {punto}: faltan {', '.join(map(str, nums))}")

    libres = con.execute("SELECT * FROM mensajes_libres ORDER BY id DESC LIMIT 10").fetchall()
    print(f"\n=== ÚLTIMOS MENSAJES LIBRES: {len(libres)} ===")
    for m in libres:
        nota = f"  ⚠️ {m['nota']}" if m["nota"] else ""
        print(f"💬 {time.strftime('%H:%M:%S', time.localtime(m['recibido_en']))} de {m['origen']}: {m['texto']}{nota}")


if __name__ == "__main__":
    main()
