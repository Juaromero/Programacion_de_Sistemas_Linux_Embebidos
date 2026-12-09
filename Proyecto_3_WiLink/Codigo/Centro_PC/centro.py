#!/usr/bin/env python3
"""Centro de recepción WILINK v2: receptor UDP + panel web, en un solo programa.

El panel muestra los reportes SIN VER; la persona del centro los marca como VISTOS con un clic.

Uso (en el PC del centro, con cpcd y wsbrd corriendo):
    python3 centro.py                      # UDP 1234 + panel en http://localhost:8080
    python3 centro.py --pin 4321           # pide un PIN para abrir el panel

Solo usa la biblioteca estándar de Python y archivos locales (sin internet).
"""

import argparse
import asyncio
import json
import mimetypes
import re
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import almacen
import formato
import receptor
import red

AQUI = Path(__file__).resolve().parent
WEB = AQUI / "web"
DEMORA_SEG = 5 * 60          # un reporte sin ver con más de 5 min se pinta en rojo

mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("text/javascript", ".js")


def filas(cursor):
    return [dict(f) for f in cursor.fetchall()]


def firma(con):  # [T16] SSE: «firma» de la base; si cambia, se avisa al panel
    """Cambia cada vez que llega o cambia algo: sirve para avisar al panel en vivo."""
    a = con.execute("SELECT COUNT(*), COALESCE(MAX(n),0), COALESCE(MAX(cambiado_en),0),"
                    " COALESCE(SUM(recepciones),0) FROM reportes").fetchone()
    b = con.execute("SELECT COUNT(*), COALESCE(SUM(recepciones),0) FROM a_salvo").fetchone()
    c = con.execute("SELECT COALESCE(MAX(id),0) FROM mensajes_libres").fetchone()
    return f"{tuple(a)}{tuple(b)}{tuple(c)}"


# Reportes de prueba (punto PRUEBA…): fuera de la cola de emergencias. GLOB distingue mayúsculas,
# por eso se compara con UPPER(punto).
REAL = f"UPPER(punto) NOT GLOB '{formato.PREFIJO_PRUEBA}*'"
PRUEBA = f"UPPER(punto) GLOB '{formato.PREFIJO_PRUEBA}*'"


def estado_general(con):
    ahora = time.time()
    sin_ver = filas(con.execute(
        f"SELECT * FROM reportes WHERE estado='nuevo' AND {REAL} ORDER BY prioridad, recibido_en"))  # [T17] orden del panel: más urgente primero y, dentro, la más antigua
    vistos = filas(con.execute(
        f"SELECT * FROM reportes WHERE estado<>'nuevo' AND {REAL}"
        " ORDER BY COALESCE(cambiado_en, recibido_en) DESC LIMIT 40"))
    pruebas = filas(con.execute(f"SELECT * FROM reportes WHERE {PRUEBA} ORDER BY recibido_en DESC LIMIT 20"))
    for r in sin_ver + vistos + pruebas:
        r["nombre_tipo"] = formato.TIPOS[r["tipo"]][0]
        r["radicado"] = formato.radicado("reportes", r["n"])
    salvos = filas(con.execute("SELECT * FROM a_salvo ORDER BY recibido_en DESC"))
    return {
        "ahora": ahora,
        "sin_ver": sin_ver,
        "vistos": vistos,
        "pruebas": pruebas,
        "a_salvo": salvos,
        "faltantes": {p: n for p, n in almacen.huecos(con).items() if not formato.es_prueba(p)},
        "libres": filas(con.execute("SELECT * FROM mensajes_libres ORDER BY id DESC LIMIT 30")),
        "vistos_24h": con.execute(
            f"SELECT COUNT(*) FROM reportes WHERE estado<>'nuevo' AND {REAL} AND cambiado_en >= ?",
            (ahora - 24 * 3600,)).fetchone()[0],
        "demora_seg": DEMORA_SEG,
    }


class Panel(BaseHTTPRequestHandler):
    db = "reportes.db"
    pin = ""
    server_version = "WILINK-Centro/2.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8", cache="no-store"):
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(datos)

    def autorizado(self, consulta):
        return not self.pin or self.headers.get("X-PIN", "") == self.pin or consulta.get("pin", [""])[0] == self.pin  # [T16] PIN opcional (--pin); vacío = panel abierto a la red local

    def archivo(self, ruta):
        rel = "index.html" if ruta in ("/", "/index.html") else ruta.lstrip("/")
        destino = (WEB / rel).resolve()
        if WEB not in destino.parents or not destino.is_file():  # [T16] seguridad: solo sirve archivos de web/ (evita path traversal)
            return self.enviar(404, {"error": "no existe"})
        tipo = mimetypes.guess_type(destino.name)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo.endswith("javascript"):
            tipo += "; charset=utf-8"
        cache = "public, max-age=86400" if rel.startswith("fonts/") else "no-store"
        return self.enviar(200, destino.read_bytes(), tipo, cache)

    def eventos(self):  # [T16] SSE: conexión abierta que avisa en vivo al navegador
        """Server-Sent Events: avisa al panel cada vez que cambian los datos."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")  # [T16] le dice al navegador que esto es SSE
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        con = almacen.abrir(self.db)
        anterior, ultimo_latido = None, 0
        try:
            while True:
                actual = firma(con)
                if actual != anterior:
                    self.wfile.write(f"event: cambio\ndata: {json.dumps(actual)}\n\n".encode())  # [T16] envía «cambio»: el panel pide /api/estado de nuevo
                    self.wfile.flush()
                    anterior = actual
                if time.time() - ultimo_latido > 15:          # mantiene viva la conexión
                    self.wfile.write(b": latido\n\n")
                    self.wfile.flush()
                    ultimo_latido = time.time()
                time.sleep(1)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            con.close()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        consulta = urllib.parse.parse_qs(url.query)
        if not url.path.startswith("/api/"):  # [T16] lo que no es /api/ son los archivos del panel (web/)
            return self.archivo(url.path)
        if not self.autorizado(consulta):
            return self.enviar(401, {"error": "pin"})
        if url.path == "/api/eventos":  # [T16] API: conexión SSE
            return self.eventos()
        if url.path == "/api/red":  # [T18] API: radios de la malla (red.py → D-Bus de wsbrd)
            return self.enviar(200, red.leer())
        if url.path == "/api/salud":  # [T18] API: kit USB, cpcd, wsbrd y tun0 vivos
            return self.enviar(200, red.salud())
        con = almacen.abrir(self.db)
        try:
            if url.path == "/api/estado":  # [T16] API: todo lo que muestra el panel (lee SQLite)
                return self.enviar(200, estado_general(con))
            return self.enviar(404, {"error": "no existe"})
        finally:
            con.close()

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        if not self.autorizado(urllib.parse.parse_qs(url.query)):
            return self.enviar(401, {"error": "pin"})
        m = re.fullmatch(r"/api/reportes/(\d+)/estado", url.path)  # [T16] API POST: marcar un reporte como «visto» o deshacer
        if not m:
            return self.enviar(404, {"error": "no existe"})
        try:
            largo = min(int(self.headers.get("Content-Length", 0)), 4096)
            datos = json.loads(self.rfile.read(largo) or b"{}")
            nuevo = str(datos.get("estado", ""))
            if nuevo not in ("visto", "nuevo"):
                raise ValueError
            por = str(datos.get("por", ""))[:40].strip()
            nota = str(datos.get("nota", ""))[:300].strip()
        except (ValueError, json.JSONDecodeError):
            return self.enviar(400, {"error": "se espera {\"estado\": \"visto\"} o \"nuevo\""})
        con = almacen.abrir(self.db)
        try:
            almacen.cambiar_estado(con, int(m.group(1)), nuevo, por, nota)  # [T15] guarda el cambio y lo anota en la tabla historial
        except ValueError as e:
            return self.enviar(400, {"error": str(e)})
        except KeyError as e:
            return self.enviar(404, {"error": str(e)})
        finally:
            con.close()
        que = "VISTO en el centro" if nuevo == "visto" else "vuelve a SIN VER (deshacer)"
        print(f"{receptor.hora()} 👁  {formato.radicado('reportes', int(m.group(1)))} {que}", flush=True)
        return self.enviar(200, {"ok": 1})


def main():
    ap = argparse.ArgumentParser(description="Centro de recepción WILINK: receptor UDP + panel web")
    ap.add_argument("--db", default=str(AQUI / "reportes.db"), help="archivo SQLite")  # [T15] archivo de la base SQLite (reportes.db)
    ap.add_argument("--udp", type=int, default=formato.PUERTO, help="puerto UDP de los reportes (1234)")  # [T14] puerto UDP donde llegan los reportes (1234)
    ap.add_argument("--web", type=int, default=8080, help="puerto del panel (8080)")  # [T16] puerto TCP del panel web (8080)
    ap.add_argument("--pin", default="", help="PIN para abrir el panel (vacío = sin PIN)")
    args = ap.parse_args()
    # Que cada línea del registro salga de inmediato aunque la salida vaya a un archivo o a systemd.
    sys.stdout.reconfigure(line_buffering=True)

    sock = receptor.crear_socket(args.udp)  # [T14] CONEXIÓN CON LA MALLA: abre UDP 1234 en IPv6; los reportes llegan por tun0 (wsbrd)
    threading.Thread(target=lambda: asyncio.run(receptor.escuchar(args.db, sock)), daemon=True).start()  # [T14] el receptor corre en un hilo aparte, en paralelo con el panel

    Panel.db, Panel.pin = args.db, args.pin
    try:
        web = ThreadingHTTPServer(("0.0.0.0", args.web), Panel)  # [T16] SE EXPONE EL PANEL: HTTP en 0.0.0.0:8080 (este PC y la red local)
    except OSError as e:
        raise SystemExit(f"\n❌ El puerto web {args.web} ya está en uso: probablemente el centro sigue corriendo."
                         f"\n   Ciérralo con Ctrl+C, o detenlo con:  sudo pkill -f centro.py\n   ({e})") from None
    web.daemon_threads = True
    print(f"{receptor.hora()} Panel de despacho en http://localhost:{args.web}"
          f"{'  (con PIN)' if args.pin else ''}. Ctrl+C para salir.", flush=True)
    try:
        web.serve_forever()  # [T16] atiende navegadores para siempre (un hilo por conexión)
    except KeyboardInterrupt:
        print("\nCentro detenido.")


if __name__ == "__main__":
    main()
