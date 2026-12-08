"""GT - Backend local del Gateway de Punto de Encuentro.

FastAPI + SQLite. Operacion sin conectividad externa: todo se persiste
localmente y se entrega al centro de recepcion por la malla Wi-SUN cuando
haya ruta.

El formato de reporte es el que ya acepta el receptor del centro:
    {"v":1,"id":"NUBIA-000123","p":"LaNubia","t":1795150000,
     "tipo":"S","sec":"Bloque H, piso 2","d":"Persona herida"}
"""

import json
import os
import sqlite3
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

from situaciones import ORGS, SITUACION_INDEX, SITUACIONES

DB_PATH = os.environ.get("GT_DB_PATH", "/opt/gt/data/gt.db")
GATEWAY_ID = os.environ.get("GT_GATEWAY_ID", "GT01")
GATEWAY_NAME = os.environ.get("GT_GATEWAY_NAME", "RED-EMERGENCIA-GT01")
POINT_NAME = os.environ.get("GT_POINT_NAME", "LaNubia")
ID_PREFIX = os.environ.get("GT_ID_PREFIX", "NUBIA")
MESH_STATUS_PATH = os.environ.get(
    "GT_MESH_STATUS_PATH", "/opt/gt/data/mesh-status.json"
)
# Interfaz del AP (la misma que usa gt-ap-mode.sh) y ruta completa de iw:
# /usr/sbin no siempre esta en el PATH.
AP_IFACE = os.environ.get("GT_AP_IFACE", "wlan0")
IW_BIN = os.environ.get("GT_IW_BIN", "/usr/sbin/iw")
APP_VERSION = "2.0.0"

# Limite de reportes nuevos por cliente del AP. Cada reporte sale por radio
# de a uno: un celular que envie cientos deja los reales esperando en cola.
REPORT_LIMIT = int(os.environ.get("GT_REPORT_LIMIT", "5"))
REPORT_WINDOW_S = int(os.environ.get("GT_REPORT_WINDOW_S", "600"))
REPORT_LIMIT_MSG = (
    "Ya enviaste varios reportes. Espera unos minutos; "
    "los anteriores siguen en camino."
)

# Intentos fallidos de login: por IP y por usuario+IP. El mensaje es el mismo
# exista o no el usuario.
LOGIN_MAX_FAILS = int(os.environ.get("GT_LOGIN_MAX_FAILS", "5"))
LOGIN_WINDOW_S = int(os.environ.get("GT_LOGIN_WINDOW_S", "900"))
LOGIN_LIMIT_MSG = "Demasiados intentos fallidos. Espera unos minutos e intenta de nuevo."

# Vida maxima de una sesion del panel.
SESSION_HOURS = int(os.environ.get("GT_SESSION_HOURS", "12"))


class RateWindow:
    """Cuenta eventos por clave en una ventana deslizante (en memoria).

    uvicorn corre con un solo worker, asi que un dict protegido con un lock
    alcanza. Se pierde al reiniciar gt-backend, lo cual es aceptable.
    """

    def __init__(self, limit: int, window_s: int):
        self.limit = limit
        self.window_s = window_s
        self._hits: dict = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> deque:
        hits = self._hits.setdefault(key, deque())
        while hits and now - hits[0] >= self.window_s:
            hits.popleft()
        return hits

    def retry_after(self, key: str) -> Optional[int]:
        """Segundos de espera si la clave agoto el cupo; None si puede seguir."""
        now = time.monotonic()
        with self._lock:
            hits = self._recent(key, now)
            if len(hits) >= self.limit:
                return int(self.window_s - (now - hits[0])) + 1
            return None

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._recent(key, now).append(now)
            # Sin crecimiento ilimitado: se descartan las claves sin eventos.
            for other in [k for k, v in self._hits.items() if not v]:
                del self._hits[other]

    def clear(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)


report_window = RateWindow(REPORT_LIMIT, REPORT_WINDOW_S)
login_window = RateWindow(LOGIN_MAX_FAILS, LOGIN_WINDOW_S)

# Codigos de tipo del protocolo del centro.
TIPOS = {
    "R": "rescate",
    "S": "salud",
    "F": "incendio",
    "I": "infraestructura",
    "O": "otro",
    "P": "seguridad",
}

# Compatibilidad con el esquema anterior del portal.
LEGACY_TIPOS = {
    "emergencia": "R",
    "incidente": "R",
    "servicio": "O",
    "infraestructura": "I",
    "rescale": "R",
    "rescate": "R",
    "salud": "S",
    "otro": "O",
}

# El tipo del protocolo se deriva del codigo tn de la situacion.
TN_TO_TIPO = {"T1": "S", "T2": "R", "T3": "F", "T4": "I", "T6": "O", "T7": "P"}

PRIORITIES = ("baja", "media", "alta", "critica")
STATUSES = ("nuevo", "en_revision", "en_atencion", "resuelto", "cerrado")
ATTENDED_STATUSES = ("en_atencion", "resuelto", "cerrado")
ROLES = ("admin", "responder")

app = FastAPI(
    title="GT Gateway",
    version=APP_VERSION,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------

def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def epoch_of(iso: str) -> int:
    try:
        return int(datetime.fromisoformat(iso).timestamp())
    except (ValueError, TypeError):
        return int(time.time())


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def hash_password(password: str, salt: Optional[str] = None):
    import hashlib
    import os as _os

    salt = salt or _os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 120000
    )
    return salt, digest.hex()


def normalise_tipo(value: str) -> str:
    key = (value or "").strip().lower()
    if key.upper() in TIPOS and len(key) == 1:
        return key.upper()
    if key in LEGACY_TIPOS:
        return LEGACY_TIPOS[key]
    raise HTTPException(
        status_code=422,
        detail="Tipo invalido. Valores: R (rescate), S (salud), I (infraestructura), O (otro)",
    )


def init_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,
            org TEXT,
            salt TEXT NOT NULL,
            hash TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS counters (
            name TEXT PRIMARY KEY,
            value INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY,
            origin_gateway TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT,
            priority TEXT NOT NULL,
            reporter_name TEXT,
            contact TEXT,
            status TEXT NOT NULL,
            note TEXT,
            sync_state TEXT NOT NULL DEFAULT 'pending',
            sync_attempts INTEGER NOT NULL DEFAULT 0,
            sync_after TEXT,
            last_sync_error TEXT,
            remote_id TEXT,
            confirmed_at TEXT,
            expires_at TEXT,
            tipo TEXT,
            sector TEXT,
            atendido_en TEXT,
            org TEXT,
            situacion TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status);
        CREATE INDEX IF NOT EXISTS idx_reports_sync ON reports(sync_state, sync_after);
        """
    )

    # Migracion desde instalaciones previas del portal.
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(reports)")}
    for column, ddl in (
        ("tipo", "TEXT"),
        ("sector", "TEXT"),
        ("atendido_en", "TEXT"),
        ("org", "TEXT"),
        ("situacion", "TEXT"),
    ):
        if column not in existing:
            conn.execute(f"ALTER TABLE reports ADD COLUMN {column} {ddl}")

    users_columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
    if "active" not in users_columns:
        conn.execute("ALTER TABLE users ADD COLUMN active INTEGER NOT NULL DEFAULT 1")
    if "org" not in users_columns:
        conn.execute("ALTER TABLE users ADD COLUMN org TEXT")

    conn.execute(
        "INSERT OR IGNORE INTO counters(name, value) VALUES ('report', 0)"
    )

    seeds = (
        ("admin", "admin", None, "GT_ADMIN_PASSWORD", "GtAdmin2026!"),
        ("bomberos", "responder", "bomberos", "GT_BOMBEROS_PASSWORD", "Bomberos2026!"),
        ("salud", "responder", "salud", "GT_SALUD_PASSWORD", "Salud2026!"),
        ("policia", "responder", "policia", "GT_POLICIA_PASSWORD", "Policia2026!"),
    )
    for username, role, org, env_key, default in seeds:
        row = conn.execute(
            "SELECT id, org FROM users WHERE username=?", (username,)
        ).fetchone()
        if row:
            # Si ya existia sin organismo, se lo asignamos ahora.
            if org and not row["org"]:
                conn.execute("UPDATE users SET org=? WHERE id=?", (org, row["id"]))
            continue
        salt, digest = hash_password(os.environ.get(env_key, default))
        conn.execute(
            "INSERT INTO users(username, role, org, salt, hash, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (username, role, org, salt, digest, utcnow()),
        )
    conn.commit()
    conn.close()


def next_report_id(conn: sqlite3.Connection) -> str:
    """Identificador compatible con el receptor del centro: NUBIA-000123."""
    conn.execute("UPDATE counters SET value = value + 1 WHERE name = 'report'")
    row = conn.execute("SELECT value FROM counters WHERE name = 'report'").fetchone()
    return f"{ID_PREFIX}-{row[0]:06d}"


init_db()


# --------------------------------------------------------------------------
# Autenticacion
# --------------------------------------------------------------------------

def session_cutoff() -> str:
    """Sesiones creadas antes de esto ya vencieron (mismo formato que utcnow)."""
    limit = datetime.now(timezone.utc) - timedelta(hours=SESSION_HOURS)
    return limit.isoformat(timespec="seconds")


def current_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Token requerido")
    token = authorization.split(" ", 1)[1].strip()
    conn = db()
    row = conn.execute(
        """SELECT u.username, u.role, u.org
           FROM sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token = ? AND u.active = 1 AND s.created_at >= ?""",
        (token, session_cutoff()),
    ).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=401, detail="Token invalido")
    return {"username": row["username"], "role": row["role"], "org": row["org"]}


def require_role(*roles: str):
    def dependency(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Permiso insuficiente")
        return user

    return dependency


# --------------------------------------------------------------------------
# Modelos
# --------------------------------------------------------------------------

class ReportIn(BaseModel):
    org: Optional[str] = Field(default=None, max_length=40)
    situacion: Optional[str] = Field(default=None, max_length=60)
    tipo: Optional[str] = Field(default=None, max_length=40)
    descripcion: Optional[str] = Field(default=None, max_length=2000)
    sector: Optional[str] = Field(default=None, max_length=200)
    priority: str = Field(default="media", max_length=20)
    reporter_name: Optional[str] = Field(default=None, max_length=120)
    contact: Optional[str] = Field(default=None, max_length=120)

    # Compatibilidad con el formulario anterior.
    description: Optional[str] = Field(default=None, max_length=2000)
    location: Optional[str] = Field(default=None, max_length=200)


class ReportPatch(BaseModel):
    status: str = Field(..., max_length=30)
    note: Optional[str] = Field(default=None, max_length=500)


class LoginIn(BaseModel):
    username: str = Field(..., max_length=60)
    password: str = Field(..., max_length=200)


class UserIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=8, max_length=200)
    role: str = Field(default="responder", max_length=20)
    org: Optional[str] = Field(default=None, max_length=40)


class UserPatch(BaseModel):
    password: Optional[str] = Field(default=None, min_length=8, max_length=200)
    role: Optional[str] = Field(default=None, max_length=20)
    org: Optional[str] = Field(default=None, max_length=40)
    active: Optional[bool] = None


# --------------------------------------------------------------------------
# Serializacion
# --------------------------------------------------------------------------

DELIVERY_LABEL = {
    "pending": "en_cola",
    "failed": "en_cola",
    "sent": "enviado",
    "synced": "recibido",
    "rejected": "rechazado",  # el centro respondio ERR|...: formato invalido
}


def situacion_nombre(org: Optional[str], code: Optional[str]) -> Optional[str]:
    if not org or not code:
        return None
    entry = SITUACION_INDEX.get(org, {}).get(code)
    return entry[0] if entry else None


def public_report(row: sqlite3.Row) -> dict:
    org = row["org"]
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "tipo": row["tipo"] or "O",
        "tipo_nombre": TIPOS.get(row["tipo"] or "O", "otro"),
        "org": org,
        "organismo": ORGS.get(org, {}).get("corto", "Sin asignar"),
        "situacion": row["situacion"],
        "situacion_nombre": situacion_nombre(org, row["situacion"]),
        "sector": row["sector"] or row["location"],
        "descripcion": row["description"],
        "priority": row["priority"],
        "status": row["status"],
        "delivery": DELIVERY_LABEL.get(row["sync_state"], "en_cola"),
        "recibido": row["sync_state"] == "synced",
    }


def staff_report(row: sqlite3.Row) -> dict:
    data = public_report(row)
    data.update(
        {
            "origin_gateway": row["origin_gateway"],
            "reporter_name": row["reporter_name"],
            "contact": row["contact"],
            "note": row["note"],
            "updated_at": row["updated_at"],
            "mesh_attempts": row["sync_attempts"],
            "last_error": row["last_sync_error"],
            "remote_id": row["remote_id"],
            "confirmed_at": row["confirmed_at"],
            "atendido_en": row["atendido_en"],
            "expires_at": row["expires_at"],
        }
    )
    return data


# --------------------------------------------------------------------------
# Estado del gateway
# --------------------------------------------------------------------------

def uptime_seconds() -> float:
    try:
        with open("/proc/uptime", "r", encoding="ascii") as handle:
            return float(handle.read().split()[0])
    except OSError:
        return 0.0


def ap_clients() -> Optional[int]:
    try:
        import subprocess

        result = subprocess.run(
            [IW_BIN, "dev", AP_IFACE, "station", "dump"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            return None
        return result.stdout.count("Station ")
    except (OSError, ImportError, Exception):
        return None


def disk_usage() -> dict:
    try:
        stats = os.statvfs("/")
        total = stats.f_blocks * stats.f_frsize
        free = stats.f_bavail * stats.f_frsize
        return {
            "total_gb": round(total / 1024 ** 3, 1),
            "free_gb": round(free / 1024 ** 3, 1),
        }
    except OSError:
        return {"total_gb": None, "free_gb": None}


def memory_usage() -> dict:
    values = {}
    try:
        with open("/proc/meminfo", "r", encoding="ascii") as handle:
            for line in handle:
                key, _, rest = line.partition(":")
                values[key] = int(rest.split()[0])
    except (OSError, ValueError, IndexError):
        return {"total_mb": None, "available_mb": None}
    return {
        "total_mb": values.get("MemTotal", 0) // 1024,
        "available_mb": values.get("MemAvailable", 0) // 1024,
    }


def mesh_status() -> dict:
    """Estado publicado por gt-mesh.service."""
    try:
        with open(MESH_STATUS_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {"link": "unknown", "join_state": None, "updated_at": None}


@app.get("/api/health")
def health():
    conn = db()
    total = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
    pending = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE sync_state IN ('pending','failed','sent')"
    ).fetchone()[0]
    conn.close()
    load = os.getloadavg()[0] if hasattr(os, "getloadavg") else None
    mesh = mesh_status()
    return {
        "status": "ok",
        "gateway_id": GATEWAY_ID,
        "gateway_name": GATEWAY_NAME,
        "point": POINT_NAME,
        "version": APP_VERSION,
        "time_utc": utcnow(),
        "uptime_seconds": int(uptime_seconds()),
        "load1": round(load, 2) if load is not None else None,
        "memory": memory_usage(),
        "disk": disk_usage(),
        "ap": {"ssid": GATEWAY_NAME, "clients": ap_clients()},
        "reports": {"total": total, "pending_delivery": pending},
        "mesh": {
            "link": mesh.get("link", "unknown"),
            "join_state": mesh.get("join_state"),
            "ip": mesh.get("ip"),
            "center": mesh.get("center"),
            "last_error": mesh.get("last_error"),
            # Ultimo OK del centro y reuniones ordenadas por el vigilante.
            "last_ok_at": mesh.get("last_ok_at"),
            "rejoins": mesh.get("rejoins", 0),
            "last_rejoin_at": mesh.get("last_rejoin_at"),
            "last_rejoin_reason": mesh.get("last_rejoin_reason"),
        },
    }


@app.get("/api/mesh")
def mesh_detail(user=Depends(require_role("responder", "admin"))):
    return mesh_status()


# --------------------------------------------------------------------------
# Reportes
# --------------------------------------------------------------------------

@app.get("/api/orgs")
def list_orgs():
    """Catalogo de organismos y situaciones para el formulario ciudadano."""
    return {
        "orgs": [
            {
                "id": org,
                "nombre": data["nombre"],
                "corto": data["corto"],
                "color": data["color"],
                "situaciones": [
                    {"id": code, "nombre": label}
                    for code, label, _tn in SITUACIONES[org]
                ],
            }
            for org, data in ORGS.items()
        ]
    }


def client_ip(request: Request) -> str:
    """IP del celular. uvicorn solo ve 127.0.0.1; nginx pone X-Real-IP."""
    real = (request.headers.get("x-real-ip") or "").strip()
    if real:
        return real
    return request.client.host if request.client else "desconocido"


def too_many(detail: str, retry: int) -> HTTPException:
    return HTTPException(
        status_code=429, detail=detail, headers={"Retry-After": str(retry)}
    )


@app.post("/api/reports", status_code=201)
def create_report(payload: ReportIn, request: Request):
    ip = client_ip(request)
    retry = report_window.retry_after(ip)
    if retry is not None:
        raise too_many(REPORT_LIMIT_MSG, retry)

    org = (payload.org or "").strip().lower()
    situacion = (payload.situacion or "").strip().lower()

    # El organismo destino define el codigo tn que viaja al centro.
    if org:
        if org not in ORGS:
            raise HTTPException(
                status_code=422,
                detail=f"Organismo invalido. Valores: {', '.join(ORGS)}",
            )
        if situacion:
            if situacion not in SITUACION_INDEX[org]:
                raise HTTPException(
                    status_code=422,
                    detail=f"Situacion invalida para {org}",
                )
            tn = SITUACION_INDEX[org][situacion][1]
        else:
            tn = ORGS[org]["tn_defecto"]
        tipo = TN_TO_TIPO.get(tn, "O")
    else:
        tipo = normalise_tipo(payload.tipo or "O")

    priority = (payload.priority or "media").strip().lower()
    if priority not in PRIORITIES:
        raise HTTPException(
            status_code=422,
            detail=f"Prioridad invalida. Valores: {', '.join(PRIORITIES)}",
        )

    description = (payload.descripcion or payload.description or "").strip()
    if len(description) < 5:
        raise HTTPException(
            status_code=422,
            detail="La descripcion debe tener al menos 5 caracteres",
        )

    nombre = (payload.reporter_name or "").strip()
    if len(nombre) < 2:
        raise HTTPException(
            status_code=422,
            detail="El nombre de quien reporta es obligatorio",
        )

    sector = (payload.sector or payload.location or "").strip() or None
    created = utcnow()

    conn = db()
    conn.execute("BEGIN IMMEDIATE")
    report_id = next_report_id(conn)
    conn.execute(
        """INSERT INTO reports
           (id, origin_gateway, created_at, updated_at, category, description,
            location, priority, reporter_name, contact, status, sync_state,
            tipo, sector, expires_at, org, situacion)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            report_id,
            GATEWAY_ID,
            created,
            created,
            TIPOS[tipo],
            description,
            sector,
            priority,
            nombre,
            (payload.contact or "").strip() or None,
            "nuevo",
            "pending",
            tipo,
            sector,
            None,
            org or None,
            situacion or None,
        ),
    )
    conn.commit()
    # Solo cuentan los reportes guardados, no los rechazados por validacion.
    report_window.hit(ip)
    row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    conn.close()
    return public_report(row)


@app.get("/api/reports")
def list_reports(
    status: Optional[str] = Query(default=None, max_length=30),
    limit: int = Query(default=50, ge=1, le=200),
    user=Depends(current_user),
):
    # Cada organismo ve solo lo que le fue dirigido; el admin ve todo.
    where, params = [], []
    if user["role"] != "admin":
        where.append("org = ?")
        params.append(user.get("org"))
    if status:
        where.append("status = ?")
        params.append(status)
    query = "SELECT * FROM reports"
    if where:
        query += " WHERE " + " AND ".join(where)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    conn = db()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [staff_report(row) for row in rows]


@app.get("/api/reports/public")
def public_reports(limit: int = Query(default=20, ge=1, le=100)):
    conn = db()
    rows = conn.execute(
        """SELECT * FROM reports
           WHERE status != 'cerrado'
           ORDER BY created_at DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    return [public_report(row) for row in rows]


@app.get("/api/reports/{report_id}")
def get_report(report_id: str):
    conn = db()
    row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    return public_report(row)


@app.patch("/api/reports/{report_id}")
def update_report(
    report_id: str,
    payload: ReportPatch,
    user=Depends(require_role("responder", "admin")),
):
    status = payload.status.strip().lower()
    if status not in STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"Estado invalido. Valores: {', '.join(STATUSES)}",
        )
    conn = db()
    row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Reporte no encontrado")

    # Un organismo no puede tocar reportes dirigidos a otro.
    if user["role"] != "admin" and row["org"] != user.get("org"):
        conn.close()
        raise HTTPException(status_code=403, detail="Ese reporte es de otro organismo")

    # confirmed_at es solo "el centro confirmo" (lo escribe gt-mesh con el OK);
    # cambiar el estado local no lo toca.
    confirmed = row["confirmed_at"]
    atendido = row["atendido_en"]
    if atendido is None and status in ATTENDED_STATUSES:
        atendido = utcnow()

    conn.execute(
        """UPDATE reports
           SET status=?, note=?, updated_at=?, confirmed_at=?, atendido_en=?
           WHERE id=?""",
        (status, payload.note, utcnow(), confirmed, atendido, report_id),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    conn.close()
    return staff_report(row)


# --------------------------------------------------------------------------
# Sesiones
# --------------------------------------------------------------------------

# Sal fija para gastar el mismo tiempo de hash cuando el usuario no existe:
# asi la demora de la respuesta no revela si el usuario existe.
_DUMMY_SALT = "00" * 16


@app.post("/api/auth/login")
def login(payload: LoginIn, request: Request):
    import secrets

    username = payload.username.strip()
    ip = client_ip(request)
    ip_key = "ip:" + ip
    # Usuario + IP juntos: los fallos desde un celular no bloquean al
    # organismo en los demas, asi nadie en la Wi-Fi abierta lo deja sin entrar.
    user_key = f"user:{username.lower()}@{ip}"
    for key in (ip_key, user_key):
        retry = login_window.retry_after(key)
        if retry is not None:
            raise too_many(LOGIN_LIMIT_MSG, retry)

    conn = db()
    row = conn.execute(
        "SELECT * FROM users WHERE username=?", (username,)
    ).fetchone()
    salt = row["salt"] if row is not None else _DUMMY_SALT
    _, digest = hash_password(payload.password, salt)
    if row is None or not secrets.compare_digest(digest, row["hash"]):
        conn.close()
        login_window.hit(ip_key)
        login_window.hit(user_key)
        raise HTTPException(status_code=401, detail="Credenciales invalidas")
    if not row["active"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Usuario deshabilitado")
    login_window.clear(user_key)
    token = secrets.token_urlsafe(32)
    # Se aprovecha el login para borrar las sesiones vencidas.
    conn.execute("DELETE FROM sessions WHERE created_at < ?", (session_cutoff(),))
    conn.execute(
        "INSERT INTO sessions(token, user_id, created_at) VALUES (?,?,?)",
        (token, row["id"], utcnow()),
    )
    conn.commit()
    conn.close()
    return {
        "token": token,
        "username": row["username"],
        "role": row["role"],
        "org": row["org"],
    }


@app.post("/api/auth/logout")
def logout(user=Depends(current_user), authorization: Optional[str] = Header(default=None)):
    token = authorization.split(" ", 1)[1].strip() if authorization else ""
    conn = db()
    conn.execute("DELETE FROM sessions WHERE token=?", (token,))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.get("/api/me")
def me(user=Depends(current_user)):
    return user


# --------------------------------------------------------------------------
# Administracion de usuarios y permisos (solo rol admin)
# --------------------------------------------------------------------------

def _user_row(row: sqlite3.Row) -> dict:
    return {
        "username": row["username"],
        "role": row["role"],
        "org": row["org"],
        "active": bool(row["active"]),
        "created_at": row["created_at"],
    }


def _admin_count(conn: sqlite3.Connection, exclude: Optional[str] = None) -> int:
    query = "SELECT COUNT(*) FROM users WHERE role='admin' AND active=1"
    params: tuple = ()
    if exclude is not None:
        query += " AND username != ?"
        params = (exclude,)
    return conn.execute(query, params).fetchone()[0]


@app.get("/api/users")
def list_users(user=Depends(require_role("admin"))):
    conn = db()
    rows = conn.execute(
        "SELECT username, role, org, active, created_at FROM users ORDER BY username"
    ).fetchall()
    conn.close()
    return [_user_row(row) for row in rows]


@app.post("/api/users", status_code=201)
def create_user(payload: UserIn, user=Depends(require_role("admin"))):
    role = payload.role.strip().lower()
    if role not in ROLES:
        raise HTTPException(status_code=422, detail="Rol invalido. Valores: admin, responder")
    org = (payload.org or "").strip().lower() or None
    if org and org not in ORGS:
        raise HTTPException(
            status_code=422, detail=f"Organismo invalido. Valores: {', '.join(ORGS)}"
        )
    if role == "responder" and not org:
        raise HTTPException(status_code=422, detail="Un organismo requiere 'org'")
    username = payload.username.strip().lower()
    if not username.replace("_", "").replace("-", "").replace(".", "").isalnum():
        raise HTTPException(status_code=422, detail="Nombre de usuario invalido")

    salt, digest = hash_password(payload.password)
    conn = db()
    try:
        conn.execute(
            """INSERT INTO users(username, role, org, salt, hash, active, created_at)
               VALUES (?,?,?,?,?,1,?)""",
            (username, role, org, salt, digest, utcnow()),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=409, detail="El usuario ya existe")
    conn.close()
    return {"username": username, "role": role, "org": org, "active": True}


@app.patch("/api/users/{username}")
def update_user(username: str, payload: UserPatch, user=Depends(require_role("admin"))):
    username = username.strip().lower()
    conn = db()
    row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if payload.role is not None:
        role = payload.role.strip().lower()
        if role not in ROLES:
            conn.close()
            raise HTTPException(status_code=422, detail="Rol invalido. Valores: admin, responder")
        if row["role"] == "admin" and role != "admin" and _admin_count(conn, username) == 0:
            conn.close()
            raise HTTPException(status_code=409, detail="Debe quedar al menos un administrador activo")
        conn.execute("UPDATE users SET role=? WHERE username=?", (role, username))

    if payload.org is not None:
        org = payload.org.strip().lower() or None
        if org and org not in ORGS:
            conn.close()
            raise HTTPException(
                status_code=422,
                detail=f"Organismo invalido. Valores: {', '.join(ORGS)}",
            )
        conn.execute("UPDATE users SET org=? WHERE username=?", (org, username))

    if payload.active is not None:
        if username == user["username"] and not payload.active:
            conn.close()
            raise HTTPException(status_code=409, detail="No podes deshabilitar tu propio usuario")
        if row["role"] == "admin" and not payload.active and _admin_count(conn, username) == 0:
            conn.close()
            raise HTTPException(status_code=409, detail="Debe quedar al menos un administrador activo")
        conn.execute(
            "UPDATE users SET active=? WHERE username=?",
            (1 if payload.active else 0, username),
        )
        if not payload.active:
            conn.execute(
                "DELETE FROM sessions WHERE user_id=?", (row["id"],)
            )

    if payload.password is not None:
        salt, digest = hash_password(payload.password)
        conn.execute(
            "UPDATE users SET salt=?, hash=? WHERE username=?", (salt, digest, username)
        )
        if username != user["username"]:
            conn.execute("DELETE FROM sessions WHERE user_id=?", (row["id"],))

    conn.commit()
    updated = conn.execute(
        "SELECT username, role, active, created_at FROM users WHERE username=?", (username,)
    ).fetchone()
    conn.close()
    return _user_row(updated)


@app.get("/api/stats")
def stats(user=Depends(require_role("responder", "admin"))):
    conn = db()
    by_status = {
        row["status"]: row["total"]
        for row in conn.execute(
            "SELECT status, COUNT(*) AS total FROM reports GROUP BY status"
        )
    }
    by_tipo = {
        row["tipo"]: row["total"]
        for row in conn.execute(
            "SELECT tipo, COUNT(*) AS total FROM reports WHERE tipo IS NOT NULL GROUP BY tipo"
        )
    }
    pending = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE sync_state NOT IN ('synced','rejected')"
    ).fetchone()[0]
    delivered = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE sync_state = 'synced'"
    ).fetchone()[0]
    rejected = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE sync_state = 'rejected'"
    ).fetchone()[0]
    conn.close()
    return {
        "by_status": by_status,
        "by_tipo": by_tipo,
        "pending_delivery": pending,
        "delivered": delivered,
        "rejected": rejected,
    }
