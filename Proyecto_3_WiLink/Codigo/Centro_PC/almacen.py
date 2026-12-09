"""Base de datos del centro (SQLite: un solo archivo, sin servidor).

Regla de duplicados: un reporte es DUPLICADO solo si llega otra vez el mismo punto + número
+ contenido (tipo, ubicación y nombre). Si el número se repite con contenido distinto (por
ejemplo, la Pi del punto se reinició y su contador volvió a 1), se guarda como reporte NUEVO
con un aviso, para no perder ninguna emergencia.
"""

import sqlite3  # [T15] SQLite viene con Python: un archivo, sin servidor
import time

from formato import TIPO_A_SALVO

ESQUEMA = """
-- Cada reporte válido que llega deja aquí su "huella" (punto + número + contenido):
-- sirve para reconocer duplicados y para detectar números faltantes por punto.
CREATE TABLE IF NOT EXISTS secuencia (
    punto        TEXT    NOT NULL,
    numero       INTEGER NOT NULL,
    huella       TEXT    NOT NULL,                   -- tipo|ubicacion|nombre
    recibido_en  REAL    NOT NULL,
    PRIMARY KEY (punto, numero, huella)  -- [T15] la BASE prohíbe repetir punto+turno+huella → así se detectan duplicados
);

CREATE TABLE IF NOT EXISTS reportes (
    n            INTEGER PRIMARY KEY AUTOINCREMENT,  -- radicado del centro
    punto        TEXT    NOT NULL,
    numero       INTEGER NOT NULL,
    huella       TEXT    NOT NULL,
    tipo         TEXT    NOT NULL,                   -- R S F I O P
    categoria    TEXT    NOT NULL,                   -- CAP 1.2
    prioridad    INTEGER NOT NULL,                   -- 1 = más urgente
    ubicacion    TEXT    NOT NULL,
    nombre       TEXT    NOT NULL DEFAULT '',
    situacion    TEXT    NOT NULL DEFAULT '',        -- texto que eligió el ciudadano (formato del punto)
    cantidad     TEXT    NOT NULL DEFAULT '',        -- personas afectadas
    sector       TEXT    NOT NULL DEFAULT '',
    referencia   TEXT    NOT NULL DEFAULT '',
    detalle      TEXT    NOT NULL DEFAULT '',
    recibido_en  REAL    NOT NULL,
    origen       TEXT    NOT NULL,                   -- IPv6 del radio que lo entregó
    recepciones  INTEGER NOT NULL DEFAULT 1,
    aviso        TEXT    NOT NULL DEFAULT '',        -- ej.: número repetido con contenido distinto
    estado       TEXT    NOT NULL DEFAULT 'nuevo',   -- nuevo (sin ver) o visto (los demás son de la versión anterior)
    atendido_por TEXT    NOT NULL DEFAULT '',
    notas        TEXT    NOT NULL DEFAULT '',
    cambiado_en  REAL,
    UNIQUE (punto, numero, huella)
);

CREATE TABLE IF NOT EXISTS a_salvo (
    n            INTEGER PRIMARY KEY AUTOINCREMENT,
    punto        TEXT    NOT NULL,
    numero       INTEGER NOT NULL,
    huella       TEXT    NOT NULL,
    nombre       TEXT    NOT NULL,
    ubicacion    TEXT    NOT NULL,
    recibido_en  REAL    NOT NULL,
    origen       TEXT    NOT NULL,
    recepciones  INTEGER NOT NULL DEFAULT 1,
    aviso        TEXT    NOT NULL DEFAULT '',
    UNIQUE (punto, numero, huella)
);

CREATE TABLE IF NOT EXISTS mensajes_libres (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    texto        TEXT    NOT NULL,
    origen       TEXT    NOT NULL,
    recibido_en  REAL    NOT NULL,
    nota         TEXT    NOT NULL DEFAULT ''          -- motivo si era un reporte con error
);

CREATE TABLE IF NOT EXISTS historial (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    n            INTEGER NOT NULL,                   -- radicado en la tabla reportes
    estado_antes TEXT    NOT NULL,
    estado_nuevo TEXT    NOT NULL,
    por          TEXT    NOT NULL DEFAULT '',
    nota         TEXT    NOT NULL DEFAULT '',
    en           REAL    NOT NULL
);
"""

# El panel solo usa "nuevo" (nadie lo ha visto) y "visto" (la persona del centro lo leyó).
# Los demás estados quedan por compatibilidad con bases de la versión anterior.
ESTADOS = ["nuevo", "visto", "verificado", "en_camino", "en_sitio", "atendido", "descartado"]
CERRADOS = ("visto", "atendido", "descartado")
AVISO_REPETIDO = "Número repetido con contenido distinto: puede que el punto se haya reiniciado"


def huella(rep: dict) -> str:  # [T15] «firma» del contenido: tipo|ubicación|nombre|cantidad|detalle
    base = f"{rep['tipo']}|{rep['ubicacion']}|{rep['nombre']}"
    extra = f"{rep.get('cantidad', '')}|{rep.get('detalle', '')}"
    return base if extra == "|" else f"{base}|{extra}"


NUEVAS_COLUMNAS = ("situacion", "cantidad", "sector", "referencia", "detalle")


def _agregar_columnas(con):
    """Bases de la versión 2: agrega las columnas del formato del punto de encuentro."""
    tiene = _columnas(con, "reportes")
    for col in NUEVAS_COLUMNAS:
        if col not in tiene:
            con.execute(f"ALTER TABLE reportes ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")


def _columnas(con, tabla):
    return {f[1] for f in con.execute(f"PRAGMA table_info({tabla})")}


def _migrar_v1(con):
    """Convierte una base de la primera versión (duplicado = punto + número) a la actual,
    conservando todos los reportes, radicados, estados e historial."""
    print("Actualizando la base de datos al nuevo control de duplicados…", flush=True)
    con.execute("PRAGMA legacy_alter_table=ON")
    con.execute("BEGIN")
    for t in ("secuencia", "reportes", "a_salvo"):
        con.execute(f"ALTER TABLE {t} RENAME TO {t}_v1")
    for sentencia in ESQUEMA.split(";"):
        if any(f"CREATE TABLE IF NOT EXISTS {t} " in sentencia for t in ("secuencia", "reportes", "a_salvo")):
            con.execute(sentencia)
    con.execute(
        "INSERT INTO reportes (n, punto, numero, huella, tipo, categoria, prioridad, ubicacion, nombre,"
        " recibido_en, origen, recepciones, estado, atendido_por, notas, cambiado_en)"
        " SELECT n, punto, numero, tipo||'|'||ubicacion||'|'||nombre, tipo, categoria, prioridad, ubicacion,"
        " nombre, recibido_en, origen, recepciones, estado, atendido_por, notas, cambiado_en FROM reportes_v1")
    con.execute(
        "INSERT INTO a_salvo (n, punto, numero, huella, nombre, ubicacion, recibido_en, origen, recepciones)"
        " SELECT n, punto, numero, 'B|'||ubicacion||'|'||nombre, nombre, ubicacion, recibido_en, origen,"
        " recepciones FROM a_salvo_v1")
    con.execute(
        "INSERT INTO secuencia (punto, numero, huella, recibido_en)"
        " SELECT punto, numero, huella, recibido_en FROM reportes"
        " UNION ALL SELECT punto, numero, huella, recibido_en FROM a_salvo")
    for t in ("secuencia", "reportes", "a_salvo"):
        con.execute(f"DROP TABLE {t}_v1")
    con.execute("COMMIT")
    print("Base de datos actualizada: no se perdió ningún reporte.", flush=True)


def abrir(ruta: str) -> sqlite3.Connection:
    con = sqlite3.connect(ruta, isolation_level=None)   # autocommit; las transacciones se abren a mano
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")       # el panel puede leer mientras el receptor escribe · [T15] WAL
    con.execute("PRAGMA synchronous=NORMAL")
    con.execute("PRAGMA busy_timeout=5000")      # panel y receptor escriben a la vez sin chocar · [T15] espera hasta 5 s
    existe = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='secuencia'").fetchone()
    if existe and "huella" not in _columnas(con, "secuencia"):
        _migrar_v1(con)
    con.executescript(ESQUEMA)
    _agregar_columnas(con)
    return con


def guardar_reporte(con, rep: dict, origen: str):
    """Guarda un reporte. Devuelve (tabla, radicado, es_duplicado, aviso)."""
    ahora = time.time()
    tabla = "a_salvo" if rep["tipo"] == TIPO_A_SALVO else "reportes"
    h = huella(rep)
    con.execute("BEGIN IMMEDIATE")  # [T15] transacción: se guarda todo o nada
    try:
        try:
            con.execute("INSERT INTO secuencia (punto, numero, huella, recibido_en) VALUES (?,?,?,?)",  # [T15] consultas con ? (parámetros): evitan inyección SQL
                        (rep["punto"], rep["numero"], h, ahora))
        except sqlite3.IntegrityError:  # [T15] la base se quejó: es un DUPLICADO
            # Mismo punto + número + contenido: es el mismo reporte que llega otra vez.
            fila = con.execute(f"SELECT n FROM {tabla} WHERE punto=? AND numero=? AND huella=?",
                               (rep["punto"], rep["numero"], h)).fetchone()
            if fila:
                con.execute(f"UPDATE {tabla} SET recepciones = recepciones + 1 WHERE n=?", (fila["n"],))  # [T15] solo cuenta cuántas veces llegó
            con.execute("COMMIT")
            return tabla, (fila["n"] if fila else None), True, ""

        otro = con.execute("SELECT 1 FROM secuencia WHERE punto=? AND numero=? AND huella<>?",  # [T15] mismo turno con otro contenido → nuevo, con aviso de reinicio del punto
                           (rep["punto"], rep["numero"], h)).fetchone()
        aviso = AVISO_REPETIDO if otro else ""
        if tabla == "a_salvo":
            cur = con.execute(
                "INSERT INTO a_salvo (punto, numero, huella, nombre, ubicacion, recibido_en, origen, aviso)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (rep["punto"], rep["numero"], h, rep["nombre"], rep["ubicacion"], ahora, origen, aviso))
        else:
            cur = con.execute(
                "INSERT INTO reportes (punto, numero, huella, tipo, categoria, prioridad, ubicacion, nombre,"
                " situacion, cantidad, sector, referencia, detalle, recibido_en, origen, aviso)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rep["punto"], rep["numero"], h, rep["tipo"], rep["categoria"], rep["prioridad"],
                 rep["ubicacion"], rep["nombre"], rep.get("situacion", ""), rep.get("cantidad", ""),
                 rep.get("sector", ""), rep.get("referencia", ""), rep.get("detalle", ""),
                 ahora, origen, aviso))
        con.execute("COMMIT")  # [T15] confirma la transacción
        return tabla, cur.lastrowid, False, aviso
    except Exception:
        con.execute("ROLLBACK")  # [T15] si algo falló, se deshace: nunca queda un reporte a medias
        raise


def guardar_libre(con, texto: str, origen: str, nota: str = ""):
    cur = con.execute("INSERT INTO mensajes_libres (texto, origen, recibido_en, nota) VALUES (?,?,?,?)",
                      (texto, origen, time.time(), nota))
    return cur.lastrowid


def huecos(con):  # [T15] turnos faltantes por punto (llegaron 7 y 9 → [8])
    """Números faltantes por punto: {punto: [8, 12, ...]} (entre el menor y el mayor recibido)."""
    faltan = {}
    for fila in con.execute("SELECT punto, MIN(numero) a, MAX(numero) b, COUNT(DISTINCT numero) c"
                            " FROM secuencia GROUP BY punto"):
        if fila["b"] - fila["a"] + 1 == fila["c"]:
            continue
        tiene = {r[0] for r in con.execute("SELECT DISTINCT numero FROM secuencia WHERE punto=?", (fila["punto"],))}
        faltan[fila["punto"]] = [k for k in range(fila["a"], fila["b"] + 1) if k not in tiene]
    return faltan


def cambiar_estado(con, n: int, nuevo: str, por: str = "", nota: str = ""):
    if nuevo not in ESTADOS:
        raise ValueError(f"estado desconocido: {nuevo}")
    con.execute("BEGIN IMMEDIATE")
    try:
        fila = con.execute("SELECT estado FROM reportes WHERE n=?", (n,)).fetchone()
        if fila is None:
            raise KeyError(f"no existe el reporte {n}")
        ahora = time.time()
        con.execute("UPDATE reportes SET estado=?, cambiado_en=?,"
                    " atendido_por=CASE WHEN ?<>'' THEN ? ELSE atendido_por END,"
                    " notas=CASE WHEN ?<>'' THEN TRIM(notas || char(10) || ?) ELSE notas END WHERE n=?",
                    (nuevo, ahora, por, por, nota, nota, n))
        con.execute("INSERT INTO historial (n, estado_antes, estado_nuevo, por, nota, en) VALUES (?,?,?,?,?,?)",  # [T15] auditoría: quién cambió el estado y cuándo
                    (n, fila["estado"], nuevo, por, nota, ahora))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
