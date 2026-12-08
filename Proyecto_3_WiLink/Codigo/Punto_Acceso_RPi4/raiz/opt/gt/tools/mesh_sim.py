"""GT - Simulador del radio Silent Smart (firmware SoC Socket) y del centro.

Imita la consola REAL del firmware (capturada en la Pi el 2026-12-04) y al
centro de recepcion WILINK v2, para probar `mesh.py` sin hardware:

    python3 mesh_sim.py            # imprime la ruta del PTY y queda escuchando
    GT_MESH_PORT=/dev/pts/N python3 mesh.py

Consola (como el firmware real):
    eco del comando + "\\r\\r\\n", prompt "> "
    wisun get wisun        -> "wisun.join_state = Operational (5)" ...
    wisun udp_client       -> "[Socket created: N]"  (o Failed to allocate)
    wisun socket_write N <ipv6> <puerto> <texto>  -> solo el prompt
    wisun socket_read N    -> las respuestas del centro para ese socket
    wisun socket_close N   -> "[Socket closed: N]"
    wisun disconnect       -> "[Disconnecting]" / "[Disconnected]"
    wisun join_fan11       -> pasos 3-4 y de nuevo Operational a los
                              GT_SIM_JOIN_SECONDS (como el radio real, ~1 min)

Centro (contrato 2.4): a `PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle`
responde `OK|PUNTO|turno|CR-0001` (mismo turno y contenido -> mismo CR) o
`ERR|PUNTO|turno|motivo`; un texto sin `|` ni `;` no recibe respuesta. La
respuesta se guarda en el socket que envio y solo sale con `socket_read`.

Variables:
    GT_SIM_JOIN=0        arranca sin unirse a la red (Select PAN)
    GT_SIM_DROP=0.25     fraccion de mensajes que se pierden (sin respuesta)
    GT_SIM_REJECT=1      el centro responde ERR a todo
    GT_SIM_DELAY=1.2     segundos hasta que la respuesta esta disponible
    GT_SIM_LATENCY=0.15  segundos de "procesamiento" por comando
    GT_SIM_SOCKETS=8     tamano de la tabla de sockets del radio
    GT_SIM_FIRST_SOCKET=40  primer numero de socket
    GT_SIM_LOG=ruta      registra cada payload enviado (una linea por envio)
    GT_SIM_CMDLOG=ruta   registra cada comando recibido
    GT_SIM_JOIN_SECONDS=3   lo que tarda en volver a Operational tras join_fan11
    GT_SIM_CONTROL=ruta  archivo que se relee en cada comando; palabras:
                         parent_dead  -> lo enviado se pierde (padre caido, F4)
                         center_off   -> el centro no responde
                         stuck_join   -> sin Operational hasta un join_fan11 (F9)
                         Al volver a unirse, el radio toma un padre sano: se
                         borra parent_dead y stuck_join del archivo.
"""

import os
import pty
import random
import re
import select
import sys
import time

JOIN_OK = os.environ.get("GT_SIM_JOIN", "1") not in ("0", "", "no")
DROP = float(os.environ.get("GT_SIM_DROP", "0"))
REJECT = os.environ.get("GT_SIM_REJECT", "0") not in ("0", "", "no")
DELAY = float(os.environ.get("GT_SIM_DELAY", "1.2"))
LATENCY = float(os.environ.get("GT_SIM_LATENCY", "0.15"))
CAPACITY = int(os.environ.get("GT_SIM_SOCKETS", "8"))
JOIN_SECONDS = float(os.environ.get("GT_SIM_JOIN_SECONDS", "3"))
CONTROL = os.environ.get("GT_SIM_CONTROL", "")
NODE_IP = os.environ.get("GT_SIM_IP", "fd12:3456::4e97:a1ff:fe68:d0de")
CENTER_IP = os.environ.get("GT_SIM_CENTER", "fd12:3456::b635:22ff:fe98:2361")

PROMPT = "> "
WRITE_RE = re.compile(
    r"^wisun\s+socket_write\s+(\d+)\s+(\S+)\s+(\d+)\s+(.+)$", re.I
)

state = {
    "next_id": int(os.environ.get("GT_SIM_FIRST_SOCKET", "40")),
    "open": set(),
    "inbox": {},       # socket -> [(disponible_en, linea)]
    "radicados": {},   # (punto, turno, contenido) -> CR
    "seq": 0,
    "dropped": 0,
    "joined": JOIN_OK,
    "join_at": None,     # time.time() en que vuelve a Operational
}


def control() -> set:
    if not CONTROL:
        return set()
    try:
        with open(CONTROL, "r", encoding="utf-8") as handle:
            return set(handle.read().split())
    except OSError:
        return set()


def heal_control() -> None:
    """Tras volver a unirse, el radio tiene un padre sano."""
    words = control() - {"parent_dead", "stuck_join"}
    if CONTROL:
        try:
            with open(CONTROL, "w", encoding="utf-8") as handle:
                handle.write(" ".join(sorted(words)))
        except OSError:
            pass


def join_state() -> str:
    if state["join_at"] is not None:
        if time.time() >= state["join_at"]:
            state["join_at"] = None
            state["joined"] = True
            heal_control()
        else:
            return "Configure Routing (4)"
    if not state["joined"]:
        return "Disconnected (0)" if state.get("disconnected") else "Select PAN (1)"
    if "stuck_join" in control():
        return "Configure Routing (4)"
    return "Operational (5)"


def out(master: int, text: str) -> None:
    try:
        os.write(master, text.encode("utf-8", "replace"))
    except OSError:
        pass


def log_to(var: str, text: str) -> None:
    path = os.environ.get(var)
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    except OSError:
        pass


def center_reply(payload: str):
    """Respuesta del centro WILINK v2 a un datagrama (None = no responde)."""
    if "|" not in payload and ";" not in payload:
        return None  # "mensaje libre": se guarda y no se responde
    fields = payload.split("|")
    punto = (fields[0] if fields else "").upper()
    turno = fields[1] if len(fields) > 1 else "?"
    if REJECT:
        return f"ERR|{punto}|{turno}|rechazo de prueba (GT_SIM_REJECT)"
    if len(fields) != 8:
        return f"ERR|{punto}|{turno}|se esperaban 8 campos y llegaron {len(fields)}"
    _, turno, tn, cn = fields[:4]
    if not turno.isdigit():
        return f"ERR|{punto}|{turno}|turno invalido"
    if not re.fullmatch(r"T[1-7]", tn):  # T7 = Seguridad / Policia (centro, 2026-12-05)
        return f"ERR|{punto}|{turno}|situacion invalida: {tn}"
    if not re.fullmatch(r"C[0-4]", cn):
        return f"ERR|{punto}|{turno}|personas invalido: {cn}"
    key = (punto, turno, payload)
    if key not in state["radicados"]:
        state["seq"] += 1
        state["radicados"][key] = f"CR-{state['seq']:04d}"
    return f"OK|{punto}|{int(turno)}|{state['radicados'][key]}"


def banner(master: int) -> None:
    out(master, "\r\n[Silent Smart] wisun_soc_socket\r\n" + PROMPT)


def handle(master: int, line: str) -> None:
    line = line.strip()
    echo = line + "\r\r\n"
    if not line:
        out(master, "\r\r\n" + PROMPT)
        return
    log_to("GT_SIM_CMDLOG", line)
    if not line.lower().startswith("wisun"):
        out(master, echo + f"[ERR] unknown command: {line}\r\n" + PROMPT)
        return

    time.sleep(LATENCY)
    parts = line[5:].strip().split()
    verb = parts[0].lower() if parts else ""

    if verb == "get" and len(parts) >= 2 and parts[1].lower() == "wisun":
        current = join_state()
        if current.startswith("Operational"):
            body = (
                "wisun.network_name = Wi-SUN Network\r\r\n"
                f"wisun.join_state = {current}\r\r\n"
                f"wisun.ip_address_global = {NODE_IP}\r\r\n"
                f"wisun.ip_address_border_router = {CENTER_IP}\r\r\n"
            )
        else:
            body = (
                "wisun.network_name = Wi-SUN Network\r\r\n"
                f"wisun.join_state = {current}\r\r\n"
                "wisun.ip_address_global = (null)\r\r\n"
            )
        out(master, echo + body + PROMPT)
        return

    if verb == "disconnect":
        if not state["joined"] and state["join_at"] is None:
            out(master, echo + "[Failed: already disconnected]\r\n" + PROMPT)
            return
        state["joined"], state["join_at"], state["disconnected"] = False, None, True
        state["open"].clear()
        state["inbox"].clear()
        out(master, echo + "[Disconnecting]\r\n" + PROMPT + "[Disconnected]\r\n")
        return

    if verb in ("join_fan11", "j11"):
        state["disconnected"] = False
        state["join_at"] = time.time() + JOIN_SECONDS
        out(master, echo + "[Join state: Acquire PAN Config (3)]\r\n\r\n"
            '[Connecting to "WILINK"]\r\n' + PROMPT)
        return

    if verb == "ping":
        out(master, echo + f"PING {parts[1] if len(parts) > 1 else ''}: 40 data bytes\r\n"
            "[40 bytes from target: seq=256 time=870 ms]\r\n\r\n" + PROMPT)
        return

    if verb == "udp_client":
        sid = state["next_id"]
        state["next_id"] += 1
        if len(state["open"]) >= CAPACITY:
            out(master, echo + f"[Socket created: {sid}]\r\n"
                f"[Failed to allocate socket, socket closed: {sid}]\r\n"
                f"[Socket closed: {sid}]\r\n" + PROMPT)
        else:
            state["open"].add(sid)
            out(master, echo + f"[Socket created: {sid}]\r\n" + PROMPT)
        return

    if verb == "socket_close" and len(parts) >= 2 and parts[1].isdigit():
        sid = int(parts[1])
        if sid in state["open"]:
            state["open"].discard(sid)
            state["inbox"].pop(sid, None)
            out(master, echo + f"[Socket closed: {sid}]\r\n" + PROMPT)
        else:
            out(master, echo + f"[ERR] invalid socket: {sid}\r\n" + PROMPT)
        return

    if verb == "socket_write":
        match = WRITE_RE.match(line)
        if not match:
            out(master, echo + "[ERR] usage: socket_write <id> <ipv6> <port> <data>\r\n" + PROMPT)
            return
        sock, _dest, _port, payload = match.groups()
        sid = int(sock)
        if sid not in state["open"]:
            out(master, echo + f"[ERR] invalid socket: {sid}\r\n" + PROMPT)
            return
        log_to("GT_SIM_LOG", payload)
        out(master, echo + PROMPT)
        if control() & {"parent_dead", "center_off"}:
            state["dropped"] += 1
            return
        if DROP and random.random() < DROP:
            state["dropped"] += 1
            return
        reply = center_reply(payload)
        if reply:
            state["inbox"].setdefault(sid, []).append((time.time() + DELAY, reply))
        return

    if verb == "socket_read" and len(parts) >= 2 and parts[1].isdigit():
        sid = int(parts[1])
        if sid not in state["open"]:
            out(master, echo + f"[ERR] invalid socket: {sid}\r\n" + PROMPT)
            return
        now = time.time()
        queue = state["inbox"].get(sid, [])
        ready = [text for due, text in queue if due <= now]
        state["inbox"][sid] = [(due, text) for due, text in queue if due > now]
        out(master, echo + "".join(f"{text}\r\n" for text in ready) + PROMPT)
        return

    out(master, echo + "[ERR] unsupported command\r\n" + PROMPT)


def main() -> int:
    master, slave = pty.openpty()
    slave_name = os.ttyname(slave)
    # El descriptor esclavo se mantiene abierto a proposito: si se cierra y
    # nadie mas lo tiene abierto, el PTY desaparece y `mesh.py` no lo encuentra.
    _keep_alive = slave
    print(slave_name, flush=True)
    sys.stderr.write(f"simulador escuchando en {slave_name}\n")

    banner(master)
    buffer = bytearray()

    while True:
        try:
            readable, _, _ = select.select([master], [], [], 0.2)
        except (OSError, ValueError):
            time.sleep(0.2)
            continue
        if not readable:
            continue
        try:
            chunk = os.read(master, 4096)
        except OSError:
            time.sleep(0.2)
            continue
        if not chunk:
            time.sleep(0.2)
            continue
        buffer.extend(chunk)
        while b"\n" in buffer:
            raw, _, rest = buffer.partition(b"\n")
            buffer = bytearray(rest)
            handle(master, raw.decode("utf-8", "replace").strip("\r"))

    return 0


if __name__ == "__main__":
    sys.exit(main())
