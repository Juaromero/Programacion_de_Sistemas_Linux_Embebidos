#!/usr/bin/env python3
"""¿Cuánto tarda cada radio en conectarse a la red Wi-SUN? Lo calcula con el log de wsbrd.

Toma el último arranque de wsbrd (o la hora que le digas) como "segundo 0" y muestra,
para cada radio, en qué segundo pasó por cada etapa de la unión:

    oído       el centro recibe su primer mensaje de radio
    pide cfg   el radio pide la configuración de la red (cfg-sol: se está resincronizando)
    autentic.  intercambio de llaves EAPOL (solo si el radio entra desde cero)
    dhcp       pide su dirección IPv6
    registro   registra su dirección / ruta en el centro (ARO o DAO)
    datos      primer mensaje de datos cifrado (solo lo envía un radio que ya está en la red)
    CONECTADO  = "registro"; si no hubo registro pero sí "datos", = "datos" (marcado con *)

Si un radio NO se reinició (solo se reinició el centro), conserva llaves y dirección: no pasa
por autentic./dhcp/registro y queda conectado en cuanto vuelve a mandar datos (se marca con *).

Uso (en el PC, con wsbrd corriendo como servicio):
    python3 Codigo/Scripts/tiempo_union.py                  # desde el último arranque de wsbrd
    python3 Codigo/Scripts/tiempo_union.py --desde 15:40:00 # desde una hora (ej.: cuando reiniciaste un radio)
    python3 Codigo/Scripts/tiempo_union.py --detalle        # además, la lista de eventos de cada radio
"""

import argparse
import datetime
import re
import subprocess
import sys

from wisun_nodos import NOMBRES

ETAPAS = ["oído", "pide cfg", "autentic.", "dhcp", "registro", "datos", "CONECTADO"]

RE_MAC = re.compile(r"rx-15\.4 (\S+)\s+src:((?:[0-9a-f]{2}:){7}[0-9a-f]{2})")  # [T11] «oído»: primera trama 802.15.4 del radio
RE_DHCP = re.compile(r"dhcp: rx \S+\s+src=\S*?([0-9a-f]{1,4}:[0-9a-f]{1,4})$")  # [T11] DHCPv6: pide su IPv6
RE_ARO = re.compile(r"rx-icmp ns w/ aro src:fd12:\S*?([0-9a-f]{1,4}:[0-9a-f]{1,4})$")  # [T11] registro ARO de su dirección con el padre
RE_DAO = re.compile(r"rpl: transit new\s+target=fd12:\S*?([0-9a-f]{1,4}:[0-9a-f]{1,4})/128")  # [T11] DAO de RPL: el centro aprendió su ruta


def id_de_ip(cola):
    """'fe68:d0df' -> 'd0df' (últimos 4 caracteres, como en wisun_nodos.py)."""
    return cola.split(":")[-1].zfill(4)


def leer_log(desde):
    cmd = ["journalctl", "-u", "wisun-borderrouter", "-o", "short-unix", "--no-pager", "--since", desde]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("No se pudo leer el log de wsbrd: " + r.stderr.strip())
    for linea in r.stdout.splitlines():
        partes = linea.split(" ", 3)
        if len(partes) == 4 and partes[0][:1].isdigit():
            yield float(partes[0]), partes[2], partes[3].rstrip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde", help="hora del segundo 0 (HH:MM o HH:MM:SS de hoy); por defecto, el último arranque de wsbrd")
    ap.add_argument("--detalle", action="store_true", help="mostrar la lista de eventos de cada radio")
    args = ap.parse_args()

    if args.desde:
        t0 = datetime.datetime.combine(datetime.date.today(),
                                       datetime.time.fromisoformat(args.desde)).timestamp()
        lineas = []
        for l in leer_log(args.desde):
            if l[0] > t0 + 1 and "Wi-SUN Border Router is ready" in l[2]:  # [T11] segundo 0 = wsbrd listo
                break                        # wsbrd se reinició: lo que sigue es otro arranque
            lineas.append(l)
        origen = f"desde las {args.desde}"
    else:
        lineas = list(leer_log("today"))
        listos = [(t, proc) for t, proc, txt in lineas if "Wi-SUN Border Router is ready" in txt]
        if not listos:
            sys.exit("Hoy no hay ningún arranque de wsbrd en el log. Usa --desde HH:MM.")
        t0, proc = listos[-1]
        lineas = [l for l in lineas if l[1] == proc and l[0] >= t0]
        origen = "desde que wsbrd quedó listo"

    hitos = {}       # id -> {etapa: segundos}
    eventos = {}     # id -> [(segundos, texto)]

    def marcar(nid, etapa, t, texto):
        s = t - t0
        hitos.setdefault(nid, {})
        hitos[nid].setdefault(etapa, s)
        eventos.setdefault(nid, []).append((s, texto))

    for t, _, txt in lineas:
        if t < t0:
            continue
        if m := RE_MAC.search(txt):
            tipo, nid = m.group(1), m.group(2).replace(":", "")[-4:]
            marcar(nid, "oído", t, f"rx {tipo}")
            if tipo == "data":
                marcar(nid, "datos", t, "datos")
            if tipo == "cfg-sol":
                marcar(nid, "pide cfg", t, "pide configuración")
            elif tipo == "eapol":
                marcar(nid, "autentic.", t, "autenticación (EAPOL)")
        elif m := RE_DHCP.search(txt):
            marcar(id_de_ip(m.group(1)), "dhcp", t, "pide dirección (DHCP)")
        elif m := RE_ARO.search(txt):
            marcar(id_de_ip(m.group(1)), "registro", t, "registra su dirección (ARO)")
        elif m := RE_DAO.search(txt):
            marcar(id_de_ip(m.group(1)), "registro", t, "ruta RPL hasta el centro (DAO)")

    for h in hitos.values():
        # Registrarse = ya se le puede escribir. Si no se registró pero manda datos cifrados,
        # es que siguió con su conexión anterior (no se reinició).
        if "registro" in h:
            h["CONECTADO"] = h["registro"]
        elif "datos" in h:
            h["CONECTADO"] = h["datos"]

    hora0 = datetime.datetime.fromtimestamp(t0).strftime("%H:%M:%S")
    ahora = datetime.datetime.now().timestamp() - t0
    print(f"Segundo 0 = {hora0} ({origen}); han pasado {ahora:.0f} s\n")
    if not hitos:
        print("Ningún radio ha hablado con el centro todavía.")
        return

    ancho = max(len(NOMBRES.get(n, "SIN NOMBRE")) for n in hitos)
    print(f"{'Radio':<{ancho}}  ID    " + "  ".join(f"{e:>9}" for e in ETAPAS))
    print("-" * ancho + "  ----  " + "  ".join("-" * 9 for _ in ETAPAS))
    for nid in sorted(hitos, key=lambda n: hitos[n].get("CONECTADO", 1e9)):
        h = hitos[nid]
        celdas = [f"{h[e]:>8.1f}s" if e in h else f"{'—':>9}" for e in ETAPAS]
        if "CONECTADO" in h and "registro" not in h:
            celdas[-1] = celdas[-1][1:] + "*"
        print(f"{NOMBRES.get(nid, 'SIN NOMBRE'):<{ancho}}  {nid}  " + "  ".join(celdas))

    faltan = [n for n in NOMBRES if n not in hitos.keys() or "CONECTADO" not in hitos[n]]
    faltan = [n for n in faltan if n != "2361"]
    if faltan:
        print("\nSin conectar todavía: " + ", ".join(f"{NOMBRES[n]} ({n})" for n in faltan))
    print("\n'—' = esa etapa no pasó.  * = el radio no se reinició: siguió con su conexión anterior.")

    if args.detalle:
        for nid in sorted(eventos):
            print(f"\n== {NOMBRES.get(nid, 'SIN NOMBRE')} ({nid})")
            previo = None
            for s, texto in eventos[nid]:
                if texto == "datos":
                    continue                 # demasiados; ya se ven como "rx data"
                if texto != previo:          # no repetir el mismo evento seguido
                    print(f"  {s:7.1f}s  {texto}")
                previo = texto


if __name__ == "__main__":
    main()
