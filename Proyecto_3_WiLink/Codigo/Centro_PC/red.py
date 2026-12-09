"""Estado de la red Wi-SUN: radios que conoce wsbrd (D-Bus) y cuáles responden AHORA (ping cada 60 s)."""

import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

# Últimos 4 caracteres del ID del radio -> nombre (igual que en wisun_nodos.py)
NOMBRES = {
    "2361": "Centro (PC + kit)",
    "d0df": "Repetidor 1",
    "d117": "Repetidor 2",
    "d0de": "Punto de acceso (Juan David)",
}
PREFIJO = "fd12:3456::"
BUS = ["busctl", "--system", "--json=short", "get-property", "com.silabs.Wisun.BorderRouter",  # [T18] pregunta a wsbrd por D-Bus (busctl) qué radios conoce
       "/com/silabs/Wisun/BorderRouter", "com.silabs.Wisun.BorderRouter"]


# wsbrd recuerda radios que ya no están (no guarda cuándo los escuchó por última vez).
# Para saber quién está encendido AHORA se le hace ping a cada radio, como mucho una vez por minuto
# (la red es lenta y el panel consulta cada 5 s).
REVISAR_CADA_SEG = 60
_vivos = {}                     # ip -> (hora de la revisión, ms o None)
_cerrojo = threading.Lock()


def _ping(ip):
    r = subprocess.run(["ping", "-6", "-c", "3", "-i", "0.5", "-W", "3", ip], capture_output=True, text=True)  # [T18] ping IPv6 por tun0 para saber si el radio responde AHORA
    if r.returncode != 0:
        return None
    for linea in r.stdout.splitlines():
        if "min/avg/max" in linea:
            return round(float(linea.split("=")[1].split("/")[1]))
    return 0


def _revisar(ips):
    ahora = time.time()
    with _cerrojo:
        viejos = [ip for ip in ips if ahora - _vivos.get(ip, (0, None))[0] > REVISAR_CADA_SEG]
        if viejos:
            with ThreadPoolExecutor(max_workers=8) as ex:
                for ip, ms in zip(viejos, ex.map(_ping, viejos)):
                    _vivos[ip] = (time.time(), ms)
        return {ip: _vivos[ip] for ip in ips}


KIT = "/dev/serial/by-id/usb-Silicon_Labs_J-Link_Pro_OB_border_router_000440331480-if00"  # [T9/T18] nombre fijo del puerto USB del kit


def _servicio(nombre):
    """'active', 'inactive', 'failed', 'activating'… según systemd (no toca D-Bus de wsbrd)."""
    try:
        r = subprocess.run(["systemctl", "is-active", nombre], capture_output=True, text=True, timeout=3)
        return r.stdout.strip() or "desconocido"
    except Exception:
        return "desconocido"


def salud():  # [T18] estado rápido del centro (el panel lo pide cada 10 s)
    """Estado rápido de lo que necesita el centro para recibir reportes. Barato: se consulta cada 10 s."""
    return {
        "kit": os.path.exists(KIT),                         # kit RCP conectado por USB · [T9]
        "cpcd": _servicio("cpcd"),
        "wsbrd": _servicio("wisun-borderrouter"),
        "tun0": os.path.exists("/sys/class/net/tun0"),      # wsbrd terminó de arrancar · [T11] existe tun0
    }


def _leer(prop):
    r = subprocess.run(BUS + [prop], capture_output=True, text=True, timeout=5)  # [T18] lee una propiedad D-Bus de wsbrd (Nodes o RoutingGraph)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "wsbrd no responde")
    return json.loads(r.stdout)["data"]


def _hex(mac):
    return "".join("%02x" % x for x in mac)


def _iid(mac):
    b = list(mac)
    b[0] ^= 0x02  # [T3b] EUI-64 → IPv6: se invierte el bit 0x02 (4c → 4e)
    return bytes(b)


def leer():
    """Devuelve {"radios": [...]} o {"error": "..."} si wsbrd no está disponible."""
    # Si wsbrd está apagado NO se consulta su D-Bus: la activación por D-Bus lo volvería a encender solo.
    if _servicio("wisun-borderrouter") != "active":  # [T12/T18] si wsbrd está apagado no se consulta D-Bus (lo volvería a encender)
        return {"error": "la red Wi-SUN (wsbrd) está apagada"}
    try:
        nodos = _leer("Nodes")  # [T18] lista de radios que conoce wsbrd
    except Exception as e:                                  # wsbrd apagado, sin permisos, etc.
        return {"error": f"No se pudo leer la red de wsbrd: {e}"}
    try:
        grafo = _leer("RoutingGraph")  # [T11/T18] árbol RPL: quién es el padre de quién (saltos)
    except Exception:
        grafo = []

    por_iid = {_iid(m): m for m, _ in nodos}
    padre = {}
    for ip, _lfn, padres in grafo:
        hijo = por_iid.get(bytes(ip[8:]))
        if hijo is not None and padres:
            padre[_hex(hijo)] = por_iid.get(bytes(padres[0][8:]))
    br = next((m for m, p in nodos if p.get("node_role", {}).get("data") == 0
               or p.get("is_border_router", {}).get("data")), None)

    radios = []
    for mac, p in nodos:
        v = lambda k: p.get(k, {}).get("data")
        ident = _hex(mac)[-4:]
        iid = _iid(mac)
        ip = PREFIJO + ":".join("%x" % (iid[i] << 8 | iid[i + 1]) for i in range(0, 8, 2))  # [T3b] IPv6 del radio = fd12:3456:: + EUI-64 modificado
        es_br = mac == br
        saltos, actual, vistos = 0, mac, set()
        while _hex(actual) in padre and _hex(actual) not in vistos and padre[_hex(actual)] is not None:
            vistos.add(_hex(actual))
            actual = padre[_hex(actual)]
            saltos += 1
        pa = padre.get(_hex(mac))
        if es_br:
            ruta = ""
        elif pa is None or pa == br:
            ruta = "directo al centro" if (pa == br or v("is_neighbor")) else "desconocida"
        else:
            ruta = "vía " + NOMBRES.get(_hex(pa)[-4:], "…" + _hex(pa)[-4:])
        radios.append({
            "id": ident,
            "nombre": NOMBRES.get(ident, "Sin nombre (…%s)" % ident),
            "papel": "Centro" if es_br else {1: "Router", 2: "LFN"}.get(v("node_role"), "Router"),
            "autenticado": True if es_br else bool(v("is_authenticated")),
            "ruta": ruta,
            "saltos": saltos if not es_br else 0,
            "senal": v("rsl"),
            "ip": ip,
        })
    estado = _revisar([r["ip"] for r in radios if r["papel"] != "Centro"])  # [T18] ping a cada radio, como mucho una vez por minuto
    for r in radios:
        if r["papel"] == "Centro":
            r["en_linea"], r["ping_ms"], r["revisado"] = True, None, time.time()
        else:
            r["revisado"], r["ping_ms"] = estado[r["ip"]]
            r["en_linea"] = r["ping_ms"] is not None
    radios.sort(key=lambda r: (r["papel"] != "Centro", not r["en_linea"], r["nombre"]))
    return {"radios": radios}
