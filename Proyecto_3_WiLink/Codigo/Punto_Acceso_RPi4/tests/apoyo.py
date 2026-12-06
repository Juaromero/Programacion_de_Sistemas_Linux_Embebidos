"""Apoyo común de las pruebas del punto de acceso.

Prepara el entorno ANTES de importar el código de la Pi: base temporal, archivos de
estado temporales y el nombre del punto. Nada toca /opt/gt ni el radio.

Rutas (se pueden cambiar con variables de entorno):
    GT_APP_DIR        código de la Pi        (por defecto ../raiz/opt/gt/app)
    WILINK_CENTRO_DIR código del centro      (por defecto ../../Centro_PC)
"""

import atexit
import os
import shutil
import sqlite3
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.environ.get("GT_APP_DIR", os.path.join(AQUI, "..", "raiz", "opt", "gt", "app"))
CENTRO_DIR = os.environ.get("WILINK_CENTRO_DIR", os.path.join(AQUI, "..", "..", "Centro_PC"))

TMP = tempfile.mkdtemp(prefix="wilink-pruebas-")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
os.environ.update({
    "GT_DB_PATH": os.path.join(TMP, "gt.db"),
    "GT_MESH_STATUS_PATH": os.path.join(TMP, "mesh-status.json"),
    "GT_MESH_SOCKETS_PATH": os.path.join(TMP, "mesh-sockets.json"),
    "GT_MESH_LOCK": os.path.join(TMP, "gt-mesh.lock"),
    "GT_POINT_NAME": "LaNubia",
    "GT_ID_PREFIX": "NUBIA",
    "GT_MESH_DEBUG": "0",
    # Contraseñas SOLO de prueba para la base temporal (no son las de la Pi).
    "GT_ADMIN_PASSWORD": "prueba-admin-1",
    "GT_BOMBEROS_PASSWORD": "prueba-bomberos-1",
    "GT_SALUD_PASSWORD": "prueba-salud-1",
    "GT_POLICIA_PASSWORD": "prueba-policia-1",
})
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

# Misma tabla `reports` que crea main.init_db (más la columna payload de gt-mesh).
ESQUEMA_REPORTS = """
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY, origin_gateway TEXT NOT NULL DEFAULT 'GT01',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'otro', description TEXT NOT NULL,
    location TEXT, priority TEXT NOT NULL DEFAULT 'media', reporter_name TEXT,
    contact TEXT, status TEXT NOT NULL DEFAULT 'nuevo', note TEXT,
    sync_state TEXT NOT NULL DEFAULT 'pending', sync_attempts INTEGER NOT NULL DEFAULT 0,
    sync_after TEXT, last_sync_error TEXT, remote_id TEXT, confirmed_at TEXT,
    expires_at TEXT, tipo TEXT, sector TEXT, atendido_en TEXT, org TEXT, situacion TEXT,
    payload TEXT
);
"""


def base_nueva(nombre: str) -> str:
    """Crea una base vacía con la tabla reports y devuelve su ruta."""
    ruta = os.path.join(TMP, nombre)
    if os.path.exists(ruta):
        os.remove(ruta)
    con = sqlite3.connect(ruta)
    con.executescript(ESQUEMA_REPORTS)
    con.close()
    return ruta


def insertar(ruta: str, **campos) -> sqlite3.Row:
    """Inserta un reporte (valores por defecto razonables) y lo devuelve como Row."""
    fila = {
        "id": "NUBIA-000001", "created_at": "2026-12-05T18:06:00+00:00",
        "updated_at": "2026-12-05T18:06:00+00:00", "description": "Prueba",
        "sector": "Bloque H", "reporter_name": "Juan", "tipo": "O",
    }
    fila.update(campos)
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    columnas = ", ".join(fila)
    con.execute(f"INSERT INTO reports ({columnas}) VALUES ({', '.join('?' * len(fila))})", tuple(fila.values()))
    con.commit()
    row = con.execute("SELECT * FROM reports WHERE id=?", (fila["id"],)).fetchone()
    con.close()
    return row
