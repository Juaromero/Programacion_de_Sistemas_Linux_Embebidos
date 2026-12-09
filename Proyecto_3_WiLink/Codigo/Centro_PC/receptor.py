#!/usr/bin/env python3
"""Receptor del centro: escucha los mensajes UDP que llegan por la red Wi-SUN y los guarda.

Lo usa centro.py. También se puede correr solo, sin panel (con cpcd y wsbrd corriendo):
    python3 receptor.py                       # puerto 1234, base de datos reportes.db
    python3 receptor.py --db /ruta/otra.db --puerto 1234

Reemplaza al "buzón" de prueba. Solo usa la biblioteca estándar de Python.
"""

import argparse
import asyncio
import os
import socket
import time

import almacen
import formato

ICONO = {1: "🔴", 2: "🟠", 3: "🟡", 4: "🟢"}


def hora(t=None):
    return time.strftime("%H:%M:%S", time.localtime(t))


class Receptor(asyncio.DatagramProtocol):
    def __init__(self, con):
        self.con = con
        self.faltaban = {}
        self.transporte = None

    def connection_made(self, transporte):
        self.transporte = transporte

    def responder(self, datos, direccion):
        """Confirma al punto de acceso (le permite marcar el reporte como CONFIRMADO y dejar de reenviar)."""
        if datos and self.transporte is not None:
            self.transporte.sendto(datos, direccion)  # [T14] respuesta OK/ERR a la misma IPv6 y puerto del radio que envió
            print(f"{hora()}    ↩︎ respuesta al punto: {datos.decode()}")

    def datagram_received(self, datos, direccion):  # [T14] se ejecuta sola con CADA mensaje UDP que llega
        origen = direccion[0]
        if origen.startswith("::ffff:"):            # IPv4 vista como IPv6 (pruebas locales)
            origen = origen[7:]
        texto = datos.decode("utf-8", errors="replace").strip()
        try:
            rep = formato.interpretar(datos)  # [T13] valida el formato PUNTO|turno|Tn|Cn|…
        except formato.MensajeInvalido as e:
            almacen.guardar_libre(self.con, texto, origen, nota=str(e))
            print(f"{hora()} ⚠️  ERROR de {origen}: {e}  →  guardado como mensaje libre: {texto!r}")
            self.responder(formato.respuesta_error(e), direccion)  # [T13] mal formado → se guarda como mensaje libre y se responde ERR
            return

        if rep is None:
            i = almacen.guardar_libre(self.con, formato.texto(texto), origen)  # [T15] texto que no es reporte → tabla mensajes_libres, sin respuesta
            print(f"{hora()} 💬 MENSAJE #{i} de {origen}: {formato.texto(texto)}")
            return

        tabla, n, dup, aviso = almacen.guardar_reporte(self.con, rep, origen)  # [T15] guarda en SQLite y detecta duplicados por la huella
        codigo = formato.radicado(tabla, n) if n else "?"
        quien = f"{rep['punto']} #{rep['numero']}"
        if dup:  # [T15] duplicado (reintento del punto): no se guarda otra vez
            print(f"{hora()} ♻️  DUPLICADO {quien}: mismo turno y mismo contenido (ya estaba guardado como {codigo})")
            self.responder(formato.respuesta_ok(rep, codigo), direccion)  # [T13] duplicado → OK con el MISMO radicado
            return
        if aviso:
            print(f"{hora()} ⚠️  {quien}: {aviso}. Se guarda como reporte NUEVO.")
        if tabla == "a_salvo":
            print(f"{hora()} 🟢 A SALVO   {codigo}  {rep['nombre'] or '(sin nombre)'} en {rep['ubicacion']}  [{quien}]")
        else:
            extra = f"  ({rep['cantidad']})" if rep.get("cantidad") else ""
            icono = "🧪 PRUEBA" if formato.es_prueba(rep["punto"]) else ICONO[rep["prioridad"]]
            print(f"{hora()} {icono} {codigo}  {(rep['situacion'] or rep['nombre_tipo']).upper()}{extra}"
                  f"  |  {rep['ubicacion']}  |  {rep['nombre'] or '(sin nombre)'}"
                  f"{'  |  ' + rep['detalle'] if rep.get('detalle') else ''}  [{quien}, desde {origen}]")
        self.responder(formato.respuesta_ok(rep, codigo), direccion)  # [T13] confirma al punto: OK|PUNTO|turno|CR-xxxx (el punto deja de reintentar)
        self.avisar_huecos()

    def avisar_huecos(self):  # [T15] avisa turnos faltantes («falta el 8»)
        actuales = {p: n for p, n in almacen.huecos(self.con).items() if not formato.es_prueba(p)}
        for punto, faltan in actuales.items():
            nuevos = [k for k in faltan if k not in self.faltaban.get(punto, [])]
            if nuevos:
                print(f"{hora()} ❓ FALTAN de {punto}: {', '.join(map(str, nuevos))} (se perdieron o vienen en camino)")
        self.faltaban = actuales


def crear_socket(puerto: int) -> socket.socket:
    """Abre el puerto UDP (IPv6 y también IPv4, útil para pruebas locales)."""
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)  # [T14] socket IPv6 (AF_INET6) + UDP (SOCK_DGRAM)
    s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)  # [T14] acepta también IPv4 (pruebas locales sin la malla)
    # Sin SO_REUSEADDR: si ya hay otro receptor en el puerto, debe fallar (en UDP permitiría dos a la vez).
    try:
        s.bind(("::", puerto))  # [T14] escucha el 1234 en TODAS las interfaces, incluida tun0 (la malla Wi-SUN)
    except OSError as e:
        raise SystemExit(f"\n❌ El puerto UDP {puerto} ya está en uso: probablemente el centro (o el buzón de prueba)"
                         f" sigue corriendo en otra terminal.\n   Ciérralo con Ctrl+C, o detenlo con:  sudo pkill -f centro.py\n"
                         f"   ({e})") from None
    return s


async def escuchar(db: str, sock: socket.socket):
    con = almacen.abrir(db)
    receptor = Receptor(con)
    receptor.faltaban = almacen.huecos(con)
    await asyncio.get_running_loop().create_datagram_endpoint(lambda: receptor, sock=sock)  # [T14] asyncio conecta el socket con la clase Receptor
    total = con.execute("SELECT COUNT(*) FROM reportes").fetchone()[0]
    salvo = con.execute("SELECT COUNT(*) FROM a_salvo").fetchone()[0]
    print(f"{hora()} Receptor escuchando en UDP {sock.getsockname()[1]} "
          f"— {total} reportes y {salvo} personas a salvo en {db}.", flush=True)
    await asyncio.Event().wait()  # [T14] espera mensajes para siempre


async def main():
    ap = argparse.ArgumentParser(description="Receptor UDP del centro de recepción")
    ap.add_argument("--puerto", type=int, default=formato.PUERTO)
    ap.add_argument("--db", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "reportes.db"),
                    help="archivo SQLite")
    args = ap.parse_args()
    print("Ctrl+C para salir.")
    await escuchar(args.db, crear_socket(args.puerto))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nReceptor detenido.")
