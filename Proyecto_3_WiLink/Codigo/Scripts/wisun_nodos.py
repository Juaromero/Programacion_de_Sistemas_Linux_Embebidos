#!/usr/bin/env python3
"""Muestra los radios de la red Wi-SUN: quién es quién, por dónde se conecta y si responde.

Uso (en la Pi del centro, con wsbrd corriendo):
    sudo python3 ~/wisun_nodos.py            # lista una vez
    sudo python3 ~/wisun_nodos.py --todos    # incluye los que wsbrd recuerda pero no responden
    sudo python3 ~/wisun_nodos.py --sin-ping # rápido, sin comprobar (muestra todo lo que recuerda wsbrd)

Para ponerle nombre a un radio, agrégalo en NOMBRES con los ÚLTIMOS 4 caracteres de su ID.
"""

import json
import subprocess
import sys

# ── Edita aquí: últimos 4 caracteres del ID del radio -> nombre ────────────────
NOMBRES = {
    "2361": "Centro (PC + kit Silicon Labs)",
    "d0de": "Punto de acceso (Juan David)",
    "d0df": "Repetidor 1",
    "d117": "Repetidor 2",
}
PREFIJO = "fd12:3456::"
# ───────────────────────────────────────────────────────────────────────────────

BUS = ["busctl", "--system", "--json=short", "get-property", "com.silabs.Wisun.BorderRouter",
       "/com/silabs/Wisun/BorderRouter", "com.silabs.Wisun.BorderRouter"]


def leer(propiedad):
    r = subprocess.run(BUS + [propiedad], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("No se pudo leer '%s' de wsbrd. ¿Está corriendo wsbrd? ¿Usaste sudo?" % propiedad)
    return json.loads(r.stdout)["data"]


def mac_txt(mac):
    return "".join("%02x" % x for x in mac)


def iid_de_mac(mac):
    """Parte final de la IPv6 (los últimos 8 bytes) que corresponde a una MAC."""
    b = list(mac)
    b[0] ^= 0x02
    return bytes(b)


def ipv6_txt(iid):
    return PREFIJO + ":".join("%x" % (iid[i] << 8 | iid[i + 1]) for i in range(0, 8, 2))


def nombre(mac):
    return NOMBRES.get(mac_txt(mac)[-4:], "SIN NOMBRE")


def hacer_ping(ip):
    """Pregunta al radio AHORA (3 intentos). Devuelve el tiempo en ms, o None si no responde."""
    r = subprocess.run(["ping", "-6", "-c", "3", "-i", "0.5", "-W", "3", ip], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    for linea in r.stdout.splitlines():
        if "min/avg/max" in linea:                       # rtt min/avg/max/mdev = a/b/c/d ms
            return round(float(linea.split("=")[1].split("/")[1]))
    return 0


def main():
    con_ping = "--sin-ping" not in sys.argv
    nodos = leer("Nodes")
    try:
        grafo = leer("RoutingGraph")
    except SystemExit:
        grafo = []

    # IID (últimos 8 bytes de la IPv6) -> MAC, para traducir las rutas a nombres
    por_iid = {iid_de_mac(mac): mac for mac, _ in nodos}
    padre = {}                                           # MAC -> MAC del padre preferido
    for ip, _es_lfn, padres in grafo:
        hijo = por_iid.get(bytes(ip[8:]))
        if hijo is not None and padres:
            padre[mac_txt(hijo)] = por_iid.get(bytes(padres[0][8:]))

    def saltos(mac):
        n, actual, vistos = 0, mac, set()
        while mac_txt(actual) in padre and mac_txt(actual) not in vistos:
            vistos.add(mac_txt(actual))
            actual = padre[mac_txt(actual)]
            n += 1
            if actual is None:
                return None
        return n

    br = next((m for m, pr in nodos if pr.get("node_role", {}).get("data") == 0
               or pr.get("is_border_router", {}).get("data")), None)
    filas = []
    for mac, props in nodos:
        v = lambda k: props.get(k, {}).get("data")
        es_br = v("is_border_router") or v("node_role") == 0
        ip = ipv6_txt(iid_de_mac(mac))
        if es_br:
            ruta, papel, autent, senal, ping = "—", "Centro (BR)", "—", "—", "—"
        else:
            papel = {1: "Router", 2: "LFN"}.get(v("node_role"), "Router 1.0")
            autent = "sí" if v("is_authenticated") else "NO"
            p = padre.get(mac_txt(mac))
            n = saltos(mac)
            if p is None and not v("is_neighbor"):
                ruta = "?"
            elif p is None or p == br:
                ruta = "directo al centro"
            else:
                ruta = "vía %s (…%s)" % (nombre(p), mac_txt(p)[-4:])
            if n:
                ruta += ", %d salto%s" % (n, "" if n == 1 else "s")
            rsl = v("rsl")
            senal = "%d dBm" % rsl if rsl is not None else "—"
            ping = "—"
        filas.append((not es_br, nombre(mac), mac_txt(mac)[-4:], papel, autent, ruta, senal, ping, ip))

    # Preguntar a todos los radios a la vez (wsbrd no sabe cuándo escuchó por última vez a cada uno).
    if con_ping:
        print("Preguntando a cada radio si está encendido ahora (unos segundos)…\n")
        from concurrent.futures import ThreadPoolExecutor
        con_red = [f for f in filas if f[0]]
        with ThreadPoolExecutor(max_workers=8) as ex:
            tiempos = list(ex.map(lambda f: hacer_ping(f[8]), con_red))
        resp = {f[8]: t for f, t in zip(con_red, tiempos)}
        filas = [f[:7] + (("%d ms" % resp[f[8]]) if resp.get(f[8]) is not None else "NO responde",) + f[8:]
                 if f[0] else f for f in filas]

    filas.sort()
    cab = ("Nombre", "ID", "Papel", "Autent.", "Cómo llega al centro", "Última señal", "Ping", "IPv6")
    anchos = [max(len(str(f[i + 1])) for f in filas + [(None,) + cab]) for i in range(len(cab))]
    fmt = "  ".join("%%-%ds" % a for a in anchos)

    def tabla(titulo, lista):
        print(titulo)
        if not lista:
            print("  (ninguno)\n")
            return
        print(fmt % cab)
        print(fmt % tuple("-" * a for a in anchos))
        for f in lista:
            print(fmt % f[1:])
        print()

    centro = [f for f in filas if not f[0]]
    nodos_red = [f for f in filas if f[0]]
    if not con_ping:
        tabla("=== RADIOS QUE RECUERDA wsbrd (sin comprobar si están encendidos) ===", centro + nodos_red)
        return
    vivos = [f for f in nodos_red if f[7] != "NO responde"]
    viejos = [f for f in nodos_red if f[7] == "NO responde"]
    tabla("=== CONECTADOS AHORA ===", centro + vivos)
    if "--todos" in sys.argv:
        tabla("=== NO RESPONDEN (wsbrd los recuerda de antes) ===", viejos)
    print("Radios conectados ahora: %d" % len(vivos))
    if viejos and "--todos" not in sys.argv:
        print("(%d radio(s) que se conectaron antes no responden y no se muestran; para verlos: --todos)" % len(viejos))
    sin_nombre = [f[2] for f in vivos if f[1] == "SIN NOMBRE"]
    if sin_nombre:
        print("Radios sin nombre: %s → agrégalos en NOMBRES, al inicio del archivo." % ", ".join(sin_nombre))


if __name__ == "__main__":
    main()
