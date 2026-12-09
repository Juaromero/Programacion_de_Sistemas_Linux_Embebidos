"""GT - Puente entre la cola local y el radio Wi-SUN por UART.

El modulo Silent Smart (firmware SoC Socket) NO expone una interfaz de red en
Linux: expone una **consola de texto** por UART. Este proceso habla esa consola,
toma los reportes pendientes de SQLite y los envia por UDP a la malla.

Protocolo del firmware (115200 8N1, sin control de flujo):

    wisun get wisun                                   -> estado y IPv6 del nodo
    wisun ping <ipv6>                                 -> prueba de ruta
    wisun udp_client                                  -> abre socket, muestra <id>  [T13]
    wisun socket_write <id> <ipv6> <puerto> <texto>    -> envia  [T13]
    wisun socket_read <id>                            -> lee respuestas

Estados de entrega en la columna `sync_state`:
    pending  -> en cola, nunca se envio
    sent     -> escrito al nodo, esperando confirmacion del centro
    synced   -> el centro respondio OK|PUNTO|turno|CR-xxxx (remote_id + confirmed_at)
    failed   -> fallo, reintento programado en sync_after
    rejected -> el centro respondio ERR|PUNTO|turno|motivo; no se reintenta
"""

import json
import os
import re
import signal
import sqlite3
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Optional

from situaciones import SITUACION_INDEX

DB_PATH = os.environ.get("GT_DB_PATH", "/opt/gt/data/gt.db")
PORT = os.environ.get("GT_MESH_PORT", "/dev/ttyUSB0")
BAUD = int(os.environ.get("GT_MESH_BAUD", "115200"))
# La direccion real vive en /etc/gt/gt.env; esto es solo el respaldo.
CENTER_IP = os.environ.get(
    "GT_MESH_CENTER_IP", "fd12:3456::b635:22ff:fe98:2361"  # [T2/T13] IPv6 del centro (tun0 del PC, termina en el EUI-64 del kit …2361)
)
CENTER_PORT = int(os.environ.get("GT_MESH_CENTER_PORT", "1234"))  # [T13/T14] puerto UDP del receptor del centro
POINT_NAME = os.environ.get("GT_POINT_NAME", "LaNubia")
# Contrato con el centro: mensaje <= 180 bytes (la linea de consola admite 256
# y "wisun socket_write N <ipv6> 1234 " ya ocupa ~60).
MAX_PAYLOAD = int(os.environ.get("GT_MESH_MAX_PAYLOAD", "180"))
SPACE_MODE = os.environ.get("GT_MESH_SPACES", "underscore").strip().lower()
POLL_SECONDS = float(os.environ.get("GT_MESH_POLL_SECONDS", "5"))
# Espera en linea de la respuesta del centro tras cada envio (un reporte en
# vuelo a la vez; el enlace tarda 2-4 s por paquete).
ACK_WAIT = float(os.environ.get("GT_MESH_ACK_WAIT", "20"))
ACK_POLL = float(os.environ.get("GT_MESH_ACK_POLL", "4"))
# Sin confirmacion: reintentos a 1 y luego cada 2 min, para siempre. Solo se
# reintenta con el radio en Operational y con un reporte en vuelo a la vez
# (ACK_WAIT s cada uno), asi que el trafico ya esta limitado; una espera mas
# larga solo retrasa la entrega cuando la ruta vuelve (pruebas A y B del
# 8-dic-2026: hasta 6 min de espera con la ruta ya lista). Si el centro no
# responde, el vigilante (abajo) se encarga.
def _backoff_from_env() -> tuple:
    raw = os.environ.get("GT_MESH_BACKOFF_MINUTES", "1,2")
    try:
        values = tuple(max(1, int(x)) for x in raw.split(",") if x.strip())
    except ValueError:
        values = ()
    return values or (1, 2)


BACKOFF_MINUTES = _backoff_from_env()
# Solo cambia la etiqueta del error; NUNCA impide transmitir.
MAX_ATTEMPTS = int(os.environ.get("GT_MESH_MAX_ATTEMPTS", "12"))
REOPEN_SOCKET_AFTER = int(os.environ.get("GT_MESH_REOPEN_AFTER", "25"))
STATUS_PATH = os.environ.get(
    "GT_MESH_STATUS_PATH", "/opt/gt/data/mesh-status.json"
)
SOCKETS_PATH = os.environ.get(
    "GT_MESH_SOCKETS_PATH", "/opt/gt/data/mesh-sockets.json"
)
LOCK_PATH = os.environ.get("GT_MESH_LOCK", "/run/gt/gt-mesh.lock")
ENABLED = os.environ.get("GT_MESH_ENABLED", "1") not in ("0", "", "no", "false")
PERMIT_JOIN = ("Operational",)
# Vigilante del enlace (falla F4/F9 del 8-dic-2026): el stack del radio puede
# quedarse pegado a un padre caido o atascado en la union (pasos 3-4) por
# decenas de minutos. Si pasa esto, la Pi le ordena salir de la red y volver a
# unirse (`wisun disconnect` + `wisun join_fan11`), como hacen las redes de
# medidores: sin noticias del centro -> separarse y volver a unirse.
#   - fuera de 'Operational' mas de WATCHDOG_JOIN_MIN minutos seguidos
#     (WATCHDOG_AUTH_MIN si esta en los pasos 1-2, buscando red o
#     autenticandose), o
#   - en 'Operational' con reportes enviados y sin ningun OK del centro
#     durante WATCHDOG_NO_ACK_MIN minutos.
# Entre dos reuniones hay al menos WATCHDOG_GAP_MIN minutos; si siguen sin
# llegar OK, la espera se duplica hasta WATCHDOG_GAP_MAX_MIN (centro apagado:
# no tiene sentido reunir cada 10 min toda la noche). Un OK lo reinicia todo.
WATCHDOG_ENABLED = os.environ.get("GT_MESH_WATCHDOG", "1") not in ("0", "", "no", "false")
WATCHDOG_JOIN_MIN = float(os.environ.get("GT_MESH_WATCHDOG_JOIN_MIN", "8"))
# Pasos 1 (Select PAN) y 2 (Authenticate): la primera autenticacion lejos del
# centro puede tardar mas (falla F8); cortarla a los 8 min la reiniciaria.
WATCHDOG_AUTH_MIN = float(os.environ.get("GT_MESH_WATCHDOG_AUTH_MIN", "20"))
WATCHDOG_NO_ACK_MIN = float(os.environ.get("GT_MESH_WATCHDOG_NO_ACK_MIN", "8"))
WATCHDOG_GAP_MIN = float(os.environ.get("GT_MESH_WATCHDOG_GAP_MIN", "10"))
WATCHDOG_GAP_MAX_MIN = float(os.environ.get("GT_MESH_WATCHDOG_GAP_MAX_MIN", "40"))
# Pausa entre `wisun disconnect` y `wisun join_fan11`.
WATCHDOG_PAUSE_S = float(os.environ.get("GT_MESH_WATCHDOG_PAUSE_S", "3"))
DEBUG = os.environ.get("GT_MESH_DEBUG", "0") not in ("0", "", "no", "false")

STATUS = {
    "link": "starting",
    "port": PORT,
    "join_state": None,
    "join_step": None,
    "ip": None,
    "center": CENTER_IP,
    "center_port": CENTER_PORT,
    "socket": None,
    "sent": 0,
    "delivered": 0,
    "failed": 0,
    "rejected": 0,
    "last_error": None,
    "last_ok_at": None,
    "rejoins": 0,
    "last_rejoin_at": None,
    "last_rejoin_reason": None,
    "updated_at": None,
}


def log(msg: str) -> None:
    print(msg, flush=True)


def debug(msg: str) -> None:
    if DEBUG:
        print(f"[debug] {msg}", flush=True)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def write_status() -> None:
    STATUS["updated_at"] = now_iso()
    try:
        os.makedirs(os.path.dirname(STATUS_PATH), exist_ok=True)
        tmp = f"{STATUS_PATH}.tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(STATUS, handle, ensure_ascii=False)
        os.replace(tmp, STATUS_PATH)
    except OSError as error:
        debug(f"no se pudo escribir el estado: {error}")


# --------------------------------------------------------------------------
# Construccion del mensaje
# --------------------------------------------------------------------------

# Contrato con el centro WILINK v2 (seccion 2.2/2.3):
#   PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle
#   LANUBIA|6|T1|C0|Bloque_H|Sin_nombre|Frente_a_la_tienda|Persona_herida
TIPO_TO_TN = {
    "S": "T1",  # salud -> personas heridas / atencion medica
    "R": "T2",  # rescate -> personas atrapadas
    "F": "T3",  # incendio / fuga de gas (si se agrega al portal)
    "I": "T4",  # infraestructura -> dano estructural / via cerrada
    "O": "T6",  # otro -> agua / albergue / ayuda
    "P": "T7",  # seguridad / policia (codigo del centro desde 2026-12-05)
}
# Tipo desconocido -> T6. No hay "B": en el centro B significa "a salvo".
DEFAULT_TN = "T6"
DEFAULT_CN = "C0"  # el portal no pregunta cuantas personas hay


def sanitise(value: Optional[str]) -> str:
    """ASCII sin tildes, sin | ; " ni control; espacios y saltos -> '_'."""
    text = unicodedata.normalize("NFKD", value or "")
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[|;\"\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"\s+", "_", text.strip())
    return text


def point_code() -> str:
    code = re.sub(r"[^A-Za-z0-9_-]", "", sanitise(POINT_NAME)).upper()
    return code[:20] or "PUNTO"


def turno_of(report_id: str) -> int:
    match = re.search(r"(\d+)\s*$", report_id or "")
    return int(match.group(1)) if match else 0


def situacion_prefix(row: sqlite3.Row) -> str:
    """Nombre de la situacion elegida en el portal, para anteponerlo al
    detalle (p. ej. "Robo_en_curso"). Vacio si el reporte no tiene una."""
    keys = row.keys()
    org = row["org"] if "org" in keys else None
    code = row["situacion"] if "situacion" in keys else None
    entry = SITUACION_INDEX.get(org or "", {}).get(code or "")
    return sanitise(entry[0]) if entry else ""


def build_payload(row: sqlite3.Row) -> str:
    """Mensaje del contrato, una linea, <= MAX_PAYLOAD bytes."""
    prefix = situacion_prefix(row)
    fields = {
        "punto": point_code(),
        "turno": str(turno_of(row["id"])),
        "tn": TIPO_TO_TN.get((row["tipo"] or "").upper(), DEFAULT_TN),
        "cn": DEFAULT_CN,
        # Topes para que siempre quede espacio para el detalle (el centro
        # corta nombre en 35 de todas formas).
        "sector": sanitise(row["sector"] or row["location"])[:60].rstrip("_") or "Sin_sector",
        "nombre": sanitise(row["reporter_name"])[:35].rstrip("_") or "Sin_nombre",
        "referencia": "",  # el portal no tiene campo de referencia
        "detalle": sanitise(row["description"]),
    }
    order = ("punto", "turno", "tn", "cn", "sector", "nombre", "referencia", "detalle")

    def encode() -> str:
        values = [fields[key] for key in order]
        # La situacion va al inicio del detalle y nunca se recorta: si no
        # cabe, se recorta la descripcion (fields["detalle"]).
        if prefix:
            values[-1] = f"{prefix}:_{values[-1]}" if values[-1] else prefix
        return "|".join(values)

    body = encode()
    # Recortar primero el detalle y luego la referencia.
    for key in ("detalle", "referencia", "nombre", "sector"):
        excess = len(body.encode("ascii")) - MAX_PAYLOAD
        if excess <= 0:
            break
        keep = max(0, len(fields[key]) - excess)
        if key in ("nombre", "sector"):
            keep = max(keep, 1)
        fields[key] = fields[key][:keep].rstrip("_")
        body = encode()
    return body


def ensure_schema() -> None:
    """Columna `payload`: el texto exacto enviado, para reenviarlo igual."""
    conn = db()
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(reports)")}
    if "payload" not in columns:
        conn.execute("ALTER TABLE reports ADD COLUMN payload TEXT")
        conn.commit()
        log("gt-mesh: columna reports.payload creada")
    conn.close()


def payload_for(row: sqlite3.Row) -> str:
    """Mensaje del reporte: se genera una vez y se reenvia identico."""
    stored = row["payload"] if "payload" in row.keys() else None
    if stored and "|" in stored:
        return stored
    payload = build_payload(row)
    conn = db()
    conn.execute(
        "UPDATE reports SET payload=? WHERE id=? AND (payload IS NULL OR payload NOT LIKE '%|%')",
        (payload, row["id"]),
    )
    conn.commit()
    stored = conn.execute(
        "SELECT payload FROM reports WHERE id=?", (row["id"],)
    ).fetchone()
    conn.close()
    return stored["payload"] if stored and stored["payload"] else payload


# --------------------------------------------------------------------------
# Consola del modulo
# --------------------------------------------------------------------------

class Console:
    """Consola de texto del firmware. No conocemos el prompt, asi que se lee
    por periodo de silencio en lugar de buscar un marcador."""

    def __init__(self, port: str, baud: int):
        self.port = port
        self.baud = baud
        self.ser = None
        # Funcion que recibe todo texto leido de la consola (respuestas).
        self.listener = None

    def open(self) -> None:
        import serial  # pyserial

        self.ser = serial.Serial(
            port=self.port,
            baudrate=self.baud,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=0.1,
            write_timeout=3,
            exclusive=True,
        )
        time.sleep(0.3)
        self._flush_input()

    def close(self) -> None:
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None

    def _notify(self, text: str) -> None:
        """Pasa lo leido por el detector de respuestas del centro."""
        if text and self.listener is not None:
            try:
                self.listener(text)
            except Exception as error:  # noqa: BLE001
                log(f"gt-mesh: error procesando respuesta: {error}")

    def _flush_input(self) -> None:
        """Antes de vaciar el buffer, rescata lo que llego entre comandos
        (p. ej. una respuesta del centro) y lo pasa al detector."""
        try:
            pending = self.ser.in_waiting
            if pending:
                text = self.ser.read(pending).decode("utf-8", "replace")
                debug(f"<< (entre comandos) {text!r}")
                self._notify(text)
            self.ser.reset_input_buffer()
        except Exception:
            pass

    def drain(self, quiet: float = 0.35, total: float = 4.0) -> str:
        """Lee hasta que la linea queda en silencio `quiet` segundos."""
        buf = bytearray()
        start = time.monotonic()
        last = start
        while time.monotonic() - start < total:
            chunk = self.ser.read(self.ser.in_waiting or 1)
            if chunk:
                buf.extend(chunk)
                last = time.monotonic()
                if len(buf) > 16384:
                    break
            elif time.monotonic() - last > quiet:
                break
        text = buf.decode("utf-8", "replace")
        debug(f"<< {text!r}")
        return text

    def command(self, cmd: str, quiet: float = 0.35, total: float = 4.0) -> str:
        self._flush_input()
        line = f"{cmd}\r\n"
        debug(f">> {cmd!r}")
        self.ser.write(line.encode("ascii", "ignore"))
        self.ser.flush()
        text = self.drain(quiet=quiet, total=total)
        self._notify(text)
        return text

    def wake(self) -> str:
        self.ser.write(b"\r\n\r\n")
        self.ser.flush()
        text = self.drain(quiet=0.4, total=3.0)
        self._notify(text)
        return text

    def send(self, cmd: str) -> None:
        """Escribe una orden sin esperar la respuesta (para barridos)."""
        self.ser.write(f"{cmd}\r\n".encode("ascii", "ignore"))
        self.ser.flush()


# --------------------------------------------------------------------------
# Registro de sockets
# --------------------------------------------------------------------------
# El radio tiene una tabla de sockets limitada y solo la libera con
# `wisun socket_close`. Cada socket que abre la Pi se anota en SOCKETS_PATH;
# al (re)abrir la consola se cierran los anotados que hayan quedado de una
# sesion anterior. Nunca se cierra el servidor UDP propio del radio
# ("UDP server socket() [N]"), que tambien se anota para protegerlo.

def _load_sockets() -> dict:
    try:
        with open(SOCKETS_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return {
            "own": sorted({int(x) for x in data.get("own", [])}),
            "server": sorted({int(x) for x in data.get("server", [])}),
        }
    except (OSError, ValueError, TypeError):
        return {"own": [], "server": []}


def _save_sockets(data: dict) -> None:
    data = {
        "own": sorted(set(data.get("own", []))),
        "server": sorted(set(data.get("server", []))),
        "updated_at": now_iso(),
    }
    try:
        os.makedirs(os.path.dirname(SOCKETS_PATH), exist_ok=True)
        tmp = f"{SOCKETS_PATH}.tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(tmp, SOCKETS_PATH)
    except OSError as error:
        log(f"gt-mesh: no se pudo guardar {SOCKETS_PATH}: {error}")


def remember_socket(socket_id: int) -> None:
    data = _load_sockets()
    if socket_id in data["server"]:
        # El radio reinicio y reuso ese numero para un socket nuestro.
        data["server"] = [s for s in data["server"] if s != socket_id]
    data["own"] = list(set(data["own"]) | {socket_id})
    _save_sockets(data)


def forget_socket(socket_id: int) -> None:
    data = _load_sockets()
    data["own"] = [s for s in data["own"] if s != socket_id]
    _save_sockets(data)


SERVER_SOCKET_RE = re.compile(r"UDP server socket\(\)\s*\[(\d+)\]", re.I)


def note_server_sockets(text: str) -> None:
    """Anota el socket servidor del radio para no cerrarlo nunca."""
    found = {int(x) for x in SERVER_SOCKET_RE.findall(text or "")}
    if not found:
        return
    data = _load_sockets()
    new = not found.issubset(set(data["server"]))
    overlap = found & set(data["own"])
    if new or overlap:
        data["server"] = list(set(data["server"]) | found)
        # Si el radio reinicio y reuso el numero, ya no es nuestro.
        data["own"] = [s for s in data["own"] if s not in found]
        _save_sockets(data)
    if new:
        log(f"gt-mesh: socket servidor del radio: {sorted(found)} (protegido)")


def close_socket(console: "Console", socket_id) -> None:
    """Cierra un socket propio y lo borra del registro."""
    if not socket_id:
        return
    if socket_id in _load_sockets()["server"]:
        log(f"gt-mesh: socket {socket_id} es el servidor del radio; no se cierra")
        forget_socket(socket_id)
        return
    try:
        console.command(f"wisun socket_close {socket_id}", quiet=0.25, total=1.5)
    except Exception:  # noqa: BLE001 - queda anotado; se cierra al reabrir
        return
    forget_socket(socket_id)
    log(f"gt-mesh: socket {socket_id} cerrado")


def close_own_sockets(console: "Console", keep: Optional[int] = None) -> None:
    """Cierra los sockets anotados (de esta sesion o de una anterior)."""
    data = _load_sockets()
    stale = [s for s in data["own"] if s != keep and s not in data["server"]]
    if stale:
        log(f"gt-mesh: cerrando sockets propios anteriores: {stale}")
    for socket_id in stale:
        close_socket(console, socket_id)


JOIN_RE = re.compile(r"join_state\s*=\s*([A-Za-z ]+?)\s*\((\d)\)", re.I)
IP_RE = re.compile(r"ip_address_global\s*=\s*([0-9A-Fa-f:]+)", re.I)
# Firmware real: "[Socket created: 42]".
SOCKET_CREATED_RE = re.compile(r"Socket created:\s*(\d+)", re.I)
# Respaldo (formatos antiguos / simulador previo): "socket id = 3".
SOCKET_RE = re.compile(
    r"(?:socket\s*(?:id|fd|number)?|id)\s*[=:#]?\s*(\d{1,6})", re.I
)
ALLOC_FAILED_RE = re.compile(r"Failed to allocate socket", re.I)


def parse_state(text: str) -> tuple:
    join = JOIN_RE.search(text)
    if join:
        state = join.group(1).strip()
        step = join.group(2)
    else:
        state, step = None, None
    ip = IP_RE.search(text)
    return state, step, (ip.group(1) if ip else None)


def parse_socket(text: str) -> Optional[int]:
    """Id del socket que creo `udp_client`, o None si fallo."""
    if ALLOC_FAILED_RE.search(text or ""):
        return None
    match = SOCKET_CREATED_RE.search(text or "")
    if match:
        return int(match.group(1))
    match = SOCKET_RE.search(strip_echo(text or ""))
    if match:
        return int(match.group(1))
    return None


def open_socket(console: "Console") -> Optional[int]:
    """`wisun udp_client`, anotando el id. Si la tabla esta llena, cierra
    solo los sockets propios anotados y reintenta una vez (sin barridos)."""
    for attempt in (1, 2):
        response = console.command("wisun udp_client")
        note_server_sockets(response)
        # Aunque haya fallado, el firmware pudo crear y cerrar uno: no anotar.
        socket_id = parse_socket(response)
        if socket_id:
            remember_socket(socket_id)
            log(f"gt-mesh: socket UDP {socket_id} abierto")
            return socket_id
        log(f"gt-mesh: udp_client sin socket ({strip_echo(response).strip()!r})")
        if attempt == 1 and ALLOC_FAILED_RE.search(response):
            close_own_sockets(console)
        else:
            break
    return None


def strip_echo(text: str) -> str:
    """Quita las lineas que son el eco del comando enviado."""
    lines = []
    for line in text.splitlines():
        if line.strip().lower().startswith("wisun "):
            continue
        lines.append(line)
    return "\n".join(lines)


def is_error(text: str) -> bool:
    """Error del firmware (no del centro: OK|/ERR| los maneja el detector)."""
    lines = [
        line for line in strip_echo(text).splitlines()
        if not re.match(r"^\s*(?:>\s*)?(?:OK|ERR)\|", line, re.I)
    ]
    lowered = "\n".join(lines).lower()
    return "[err]" in lowered or "error" in lowered or "failed" in lowered


# --------------------------------------------------------------------------
# Cola
# --------------------------------------------------------------------------

def backoff_minutes(attempts: int) -> int:
    """Espera antes del proximo intento: 1, 2, 2, 2, ... min (GT_MESH_BACKOFF_MINUTES)."""
    index = max(0, min(attempts, len(BACKOFF_MINUTES)) - 1)
    return BACKOFF_MINUTES[index]


def retry_at(attempts: int) -> str:
    return (
        datetime.now(timezone.utc) + timedelta(minutes=backoff_minutes(attempts))
    ).isoformat(timespec="seconds")


# Estados que siguen esperando entrega: pending, failed y 'sent' (transmitido
# sin confirmacion todavia; su sync_after marca el siguiente intento).
def next_due(fresh: bool) -> Optional[sqlite3.Row]:
    """El reporte mas antiguo que ya toca enviar.

    fresh=True: nunca intentado; fresh=False: reintentos. El bucle alterna
    entre ambos para que un reporte nuevo no quede detras de uno que nunca
    confirma.
    """
    conn = db()
    row = conn.execute(
        f"""SELECT * FROM reports
            WHERE sync_state IN ('pending','failed','sent')
              AND (sync_after IS NULL OR sync_after <= ?)
              AND sync_attempts {'=' if fresh else '>'} 0
            ORDER BY created_at
            LIMIT 1""",
        (now_iso(),),
    ).fetchone()
    conn.close()
    return row


def pick_next(state: dict) -> Optional[sqlite3.Row]:
    prefer_fresh = state.get("turn", "fresh") == "fresh"
    row = next_due(prefer_fresh) or next_due(not prefer_fresh)
    if row is not None:
        state["turn"] = "retry" if row["sync_attempts"] == 0 else "fresh"
    return row


def mark_sent(report_id: str) -> int:
    """Transmitido: cuenta el intento y agenda el siguiente por si no hay OK.
    Devuelve el numero de intentos."""
    conn = db()
    row = conn.execute(
        "SELECT sync_attempts FROM reports WHERE id=?", (report_id,)
    ).fetchone()
    attempts = ((row["sync_attempts"] if row else 0) or 0) + 1
    conn.execute(
        """UPDATE reports
           SET sync_state='sent', sync_attempts=?, sync_after=?, updated_at=?
           WHERE id=? AND sync_state IN ('pending','failed','sent')""",
        (attempts, retry_at(attempts), now_iso(), report_id),
    )
    conn.commit()
    conn.close()
    return attempts


def note_no_ack(report_id: str, attempts: int) -> None:
    """Sin respuesta dentro de ACK_WAIT. El reintento ya quedo agendado."""
    if attempts >= MAX_ATTEMPTS:
        message = f"sin confirmacion del centro tras {attempts} intentos (sigue reintentando)"
    else:
        message = "sin confirmacion del centro"
    conn = db()
    conn.execute(
        """UPDATE reports SET last_sync_error=?
           WHERE id=? AND sync_state='sent'""",
        (message, report_id),
    )
    conn.commit()
    conn.close()


def report_state(report_id: str) -> Optional[str]:
    conn = db()
    row = conn.execute(
        "SELECT sync_state FROM reports WHERE id=?", (report_id,)
    ).fetchone()
    conn.close()
    return row["sync_state"] if row else None


def mark_synced(report_id: str, remote_id: Optional[str]) -> bool:
    conn = db()
    cur = conn.execute(
        """UPDATE reports
           SET sync_state='synced', remote_id=?, confirmed_at=?,
               updated_at=?, last_sync_error=NULL, sync_after=NULL
           WHERE id=? AND sync_state NOT IN ('synced','rejected')""",
        (remote_id or "centro", now_iso(), now_iso(), report_id),
    )
    conn.commit()
    conn.close()
    if cur.rowcount:
        STATUS["delivered"] = STATUS.get("delivered", 0) + 1
        STATUS["last_ok_at"] = now_iso()
        LINK_EVENTS["ok"] = time.monotonic()
    return bool(cur.rowcount)


def retry_now_after_ok() -> int:
    """Los reportes que esperaban su reintento pasan a enviarse ya, uno por
    ciclo. Se llama cuando hay prueba de que la ruta funciona: un OK del
    centro, o el radio que vuelve a Operational (tras una reunion, un cambio
    de padre que paso por la union o un reinicio). Devuelve cuantos se
    adelantaron."""
    now = now_iso()
    conn = db()
    cur = conn.execute(
        """UPDATE reports SET sync_after=?
           WHERE sync_state IN ('sent','failed')
             AND sync_after IS NOT NULL AND sync_after > ?""",
        (now, now),
    )
    conn.commit()
    conn.close()
    return cur.rowcount


def mark_rejected(report_id: str, reason: str) -> bool:
    """El centro respondio ERR: formato invalido. No se reintenta."""
    conn = db()
    cur = conn.execute(
        """UPDATE reports
           SET sync_state='rejected', last_sync_error=?, sync_after=NULL,
               updated_at=?
           WHERE id=? AND sync_state NOT IN ('synced','rejected')""",
        (("centro: " + reason)[:300], now_iso(), report_id),
    )
    conn.commit()
    conn.close()
    if cur.rowcount:
        STATUS["rejected"] = STATUS.get("rejected", 0) + 1
        # Un ERR tambien prueba que la ruta hasta el centro funciona.
        LINK_EVENTS["ok"] = time.monotonic()
    return bool(cur.rowcount)


def mark_failed(report_id: str, error: str) -> None:
    conn = db()
    row = conn.execute(
        "SELECT sync_attempts FROM reports WHERE id=?", (report_id,)
    ).fetchone()
    attempts = ((row["sync_attempts"] if row else 0) or 0) + 1
    conn.execute(
        """UPDATE reports
           SET sync_state='failed', sync_attempts=?,
               last_sync_error=?, sync_after=?, updated_at=?
           WHERE id=? AND sync_state NOT IN ('synced','rejected')""",
        (attempts, error[:300], retry_at(attempts), now_iso(), report_id),
    )
    conn.commit()
    conn.close()
    STATUS["failed"] = STATUS.get("failed", 0) + 1


def pending_count() -> int:
    conn = db()
    total = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE sync_state NOT IN ('synced','rejected')"
    ).fetchone()[0]
    conn.close()
    return total


# --------------------------------------------------------------------------
# Confirmacion
# --------------------------------------------------------------------------

# Respuestas del centro (contrato 2.4), una por linea, tal como las imprime
# `wisun socket_read N`:
#     OK|LANUBIA|6|CR-0010
#     ERR|LANUBIA|6|motivo...
# Se anclan al inicio de la linea (admitiendo el prompt "> " delante) para que
# el eco de `wisun socket_write ... LANUBIA|6|...` nunca cuente.
_POINT_RE = re.escape(point_code())
OK_RE = re.compile(
    rf"^(?:>\s*)?OK\|{_POINT_RE}\|(\d+)\|((?:CR|AS)-\d+)\s*$", re.I
)
ERR_RE = re.compile(rf"^(?:>\s*)?ERR\|{_POINT_RE}\|(\d+)\|(.*?)\s*$", re.I)


def parse_responses(text: str) -> list:
    """[(kind, turno, valor)] con kind 'ok' (valor=radicado) o 'err' (motivo)."""
    found = []
    for raw in (text or "").splitlines():
        line = raw.strip("\r\n\t ")
        if not line or line.lower().startswith("wisun "):
            continue
        match = OK_RE.match(line)
        if match:
            found.append(("ok", int(match.group(1)), match.group(2).upper()))
            continue
        match = ERR_RE.match(line)
        if match:
            found.append(("err", int(match.group(1)), match.group(2) or "sin motivo"))
    return found


def report_for_turno(turno: int) -> Optional[str]:
    """Reporte aun no cerrado (ni synced ni rejected) con ese turno."""
    conn = db()
    rows = conn.execute(
        "SELECT id FROM reports WHERE sync_state NOT IN ('synced','rejected')"
    ).fetchall()
    conn.close()
    for row in rows:
        if turno_of(row["id"]) == turno:
            return row["id"]
    return None


def handle_incoming(text: str) -> None:
    """Detector: se llama con TODO lo que se lee de la consola."""
    for kind, turno, value in parse_responses(text):
        report_id = report_for_turno(turno)
        if report_id is None:
            debug(f"respuesta {kind} turno {turno} sin reporte abierto (ya cerrado?)")
            continue
        if kind == "ok":
            if mark_synced(report_id, value):
                log(f"gt-mesh: {report_id} confirmado por el centro ({value})")
                moved = retry_now_after_ok()
                if moved:
                    log(f"gt-mesh: {moved} reporte(s) en espera se envian ya")
        else:
            if mark_rejected(report_id, value):
                log(f"gt-mesh: {report_id} RECHAZADO por el centro: {value}")


def scan_confirmations(console: Console, socket_id: int) -> None:
    """Lee el socket cliente; el detector procesa lo que llegue."""
    console.command(f"wisun socket_read {socket_id}")


# --------------------------------------------------------------------------
# Vigilante del enlace
# --------------------------------------------------------------------------

# Momentos (time.monotonic) que alimentan al vigilante. "ok": ultimo OK del
# centro; lo actualiza mark_synced, venga de donde venga la respuesta.
LINK_EVENTS = {"ok": None}


def is_operational(join: Optional[str]) -> bool:
    return join is not None and any(word in join for word in PERMIT_JOIN)


def watchdog_reason(
    state: dict, join: Optional[str], now: float, step: Optional[str] = None
) -> Optional[str]:
    """Motivo para reunir el radio ahora, o None. No toca el radio.

    `state` guarda (en segundos de time.monotonic):
      not_operational_since  desde cuando el radio no esta en Operational
      waiting_since          primer envio aun sin OK (None si nada espera)
      last_rejoin            ultima reunion ordenada por el vigilante
      gap_min                espera minima actual entre reuniones
    """
    if not WATCHDOG_ENABLED:
        return None
    last = state.get("last_rejoin")
    gap = state.get("gap_min", WATCHDOG_GAP_MIN)
    if last is not None and now - last < gap * 60:
        return None

    if join is not None and not is_operational(join):
        since = state.get("not_operational_since")
        limit = WATCHDOG_AUTH_MIN if step in ("1", "2") else WATCHDOG_JOIN_MIN
        if since is not None and now - since >= limit * 60:
            return f"{(now - since) / 60:.0f} min en '{join}' sin llegar a Operational"
        return None

    waiting = state.get("waiting_since")
    if join is not None and waiting is not None and now - waiting >= WATCHDOG_NO_ACK_MIN * 60:
        return f"{(now - waiting) / 60:.0f} min enviando sin ningun OK del centro"
    return None


def watchdog_observe(state: dict, join: Optional[str], now: float) -> None:
    """Actualiza los relojes del vigilante con lo que se ve en este ciclo."""
    operational = is_operational(join)
    if join is None:
        pass  # consola sin respuesta: no se sabe nada del radio
    elif operational:
        if state.get("not_operational_since") is not None:
            # Acaba de volver a Operational: la cuenta de "sin OK" empieza de
            # nuevo con el proximo envio (si no, podria reunirlo en seguida
            # por minutos que paso fuera de la red).
            state["waiting_since"] = None
        state["not_operational_since"] = None
    elif state.get("not_operational_since") is None:
        state["not_operational_since"] = now

    ok = LINK_EVENTS.get("ok")
    if ok is not None and ok != state.get("seen_ok"):
        # Llego un OK: la ruta funciona. Todo vuelve a cero.
        state["seen_ok"] = ok
        state["waiting_since"] = None
        state["gap_min"] = WATCHDOG_GAP_MIN
        state["rejoined_without_ok"] = False


def watchdog_sent(state: dict, now: float) -> None:
    """Se transmitio un reporte: si nada esperaba OK, empieza la cuenta."""
    if state.get("waiting_since") is None:
        state["waiting_since"] = now


def watchdog_idle(state: dict) -> None:
    """No queda nada por confirmar: no hay de que preocuparse."""
    state["waiting_since"] = None


def rejoin(console: "Console", state: dict, reason: str, now: float) -> None:
    """Saca el radio de la red y lo vuelve a unir. Las claves quedan
    guardadas en el radio, asi que la union no repite la autenticacion."""
    log(f"gt-mesh: VIGILANTE: {reason}; el radio sale de la red y vuelve a unirse")
    close_socket(console, state.get("socket"))
    state["socket"] = None
    state["was_operational"] = False
    STATUS["socket"] = None
    out = console.command("wisun disconnect", quiet=0.5, total=4.0)
    log(f"gt-mesh: disconnect -> {strip_echo(out).strip()[:80]!r}")
    time.sleep(WATCHDOG_PAUSE_S)
    out = console.command("wisun join_fan11", quiet=0.5, total=4.0)
    log(f"gt-mesh: join_fan11 -> {strip_echo(out).strip()[:80]!r}")

    state["last_rejoin"] = now
    # Si la proxima vez tampoco hubo OK, esperar el doble (tope GAP_MAX).
    state["gap_min"] = min(
        state.get("gap_min", WATCHDOG_GAP_MIN) * (2 if state.get("rejoined_without_ok") else 1),
        WATCHDOG_GAP_MAX_MIN,
    )
    state["rejoined_without_ok"] = True
    # Las cuentas empiezan de nuevo desde la reunion.
    state["not_operational_since"] = now
    if state.get("waiting_since") is not None:
        state["waiting_since"] = now
    STATUS["rejoins"] = STATUS.get("rejoins", 0) + 1
    STATUS["last_rejoin_at"] = now_iso()
    STATUS["last_rejoin_reason"] = reason
    STATUS["link"] = "joining"
    STATUS["last_error"] = f"vigilante: {reason}"
    write_status()


# --------------------------------------------------------------------------
# Bucle principal
# --------------------------------------------------------------------------

def run_once(console: Console, state: dict) -> None:
    state_text = console.command("wisun get wisun")

    join, step, ip = parse_state(state_text)
    STATUS["join_state"] = join
    STATUS["join_step"] = step
    STATUS["ip"] = ip

    now = time.monotonic()
    watchdog_observe(state, join, now)
    reason = watchdog_reason(state, join, now, step)
    if reason:
        rejoin(console, state, reason, now)
        return

    if join is None:
        STATUS["link"] = "degraded"
        STATUS["last_error"] = "sin respuesta de la consola del modulo"
        write_status()
        return

    if not is_operational(join):
        state["was_operational"] = False
        STATUS["link"] = "joining"
        STATUS["last_error"] = f"nodo en '{join}', esperando red"
        write_status()
        log(f"gt-mesh: nodo en '{join}' (paso {step}); no se envia todavia")
        return

    STATUS["link"] = "up"
    STATUS["last_error"] = None

    # El radio acaba de (re)llegar a Operational: lo que esperaba su
    # reintento sale ya, en lugar de esperar hasta 2 min mas.
    if not state.get("was_operational"):
        moved = retry_now_after_ok()
        if moved:
            log(f"gt-mesh: radio en Operational; {moved} reporte(s) en espera se envian ya")
    state["was_operational"] = True

    # Socket UDP reutilizable.
    if not state.get("socket"):
        socket_id = open_socket(console)
        if not socket_id:
            STATUS["link"] = "degraded"
            STATUS["last_error"] = "no se pudo abrir el socket UDP"
            write_status()
            return
        state["socket"] = socket_id
    socket_id = state["socket"]
    STATUS["socket"] = socket_id

    write_status()

    # Confirmaciones que llegaron tarde.
    scan_confirmations(console, socket_id)

    if pending_count() == 0:
        watchdog_idle(state)

    # Un solo reporte en vuelo por ciclo.
    row = pick_next(state)
    if row is None:
        return
    result = send_one(console, socket_id, row)
    if result is not None:
        # Intento sin OK (sin respuesta o error del radio): cuenta el tiempo.
        watchdog_sent(state, now)
    if result == "socket_lost":
        # El radio ya no reconoce el socket (p. ej. se reinicio): abrir otro.
        forget_socket(socket_id)
        state["socket"] = None
        STATUS["socket"] = None
    write_status()


SOCKET_LOST_RE = re.compile(r"invalid socket|socket\s+\d*\s*not found|no such socket", re.I)


def send_one(console: Console, socket_id: int, row: sqlite3.Row) -> Optional[str]:
    """Envia un reporte y espera su respuesta hasta ACK_WAIT segundos.
    Devuelve None si el centro respondio; si no: 'sent' (transmitido sin
    respuesta a tiempo), 'radio_error' o 'socket_lost' (el radio no reconoce
    el socket). Todo lo que no es None cuenta para el vigilante."""
    report_id = row["id"]
    payload = payload_for(row)
    command = f"wisun socket_write {socket_id} {CENTER_IP} {CENTER_PORT} {payload}"
    debug(f"payload {len(payload)} bytes: {payload}")
    response = console.command(command, quiet=0.5, total=8.0)
    if is_error(response):
        lines = [
            line.strip() for line in strip_echo(response).splitlines()
            if line.strip() and line.strip() != ">"
        ]
        reason = " ".join(lines)[:200] or "error sin detalle"
        mark_failed(report_id, f"radio: {reason}")
        log(f"gt-mesh: {report_id} rechazado por el radio: {reason[:120]}")
        return "socket_lost" if SOCKET_LOST_RE.search(reason) else "radio_error"
    attempts = mark_sent(report_id)
    STATUS["sent"] = STATUS.get("sent", 0) + 1
    log(f"gt-mesh: {report_id} enviado, intento {attempts} ({len(payload.encode())} bytes)")

    deadline = time.monotonic() + ACK_WAIT
    while time.monotonic() < deadline:
        time.sleep(min(ACK_POLL, max(0.0, deadline - time.monotonic())))
        scan_confirmations(console, socket_id)
        if report_state(report_id) in ("synced", "rejected"):
            return None
    note_no_ack(report_id, attempts)
    result = "sent"
    log(
        f"gt-mesh: {report_id} sin respuesta en {ACK_WAIT:.0f} s; "
        f"reintento en {backoff_minutes(attempts)} min"
    )
    return result


def main() -> int:
    if not ENABLED:
        log("gt-mesh: deshabilitado por GT_MESH_ENABLED=0; nada que hacer")
        return 0

    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    import fcntl

    lock = open(LOCK_PATH, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log("gt-mesh: ya hay otra instancia usando el puerto")
        return 1

    console = Console(PORT, BAUD)
    def on_console_text(text: str) -> None:
        note_server_sockets(text)
        handle_incoming(text)

    console.listener = on_console_text
    state = {"socket": None, "reopen_after": 0}
    iterations = 0

    def stop(signum, frame):
        log("gt-mesh: deteniendo")
        close_socket(console, state.get("socket"))
        console.close()
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    log(f"gt-mesh: puerto={PORT} baud={BAUD} centro={CENTER_IP}:{CENTER_PORT}")
    ensure_schema()

    while True:
        try:
            if console.ser is None:
                console.open()
                STATUS["link"] = "up"
                STATUS["last_error"] = None
                console.wake()
                log(f"gt-mesh: {PORT} abierto")
                # Sockets que la Pi dejo abiertos antes (reinicio, caida).
                close_own_sockets(console)

            run_once(console, state)
            iterations += 1

            if iterations >= REOPEN_SOCKET_AFTER:
                close_socket(console, state.get("socket"))
                state["socket"] = None
                iterations = 0

            time.sleep(POLL_SECONDS)

        except SystemExit:
            raise
        except Exception as error:  # noqa: BLE001 - el demonio no debe morir
            close_socket(console, state.get("socket"))
            STATUS["link"] = "down"
            STATUS["last_error"] = f"{type(error).__name__}: {error}"
            STATUS["socket"] = None
            state["socket"] = None
            write_status()
            log(f"gt-mesh: enlace caido ({STATUS['last_error']}); reintentando")
            console.close()
            time.sleep(5)


if __name__ == "__main__":
    sys.exit(main())
