"""Formatos de los mensajes que llegan al centro por la red Wi-SUN.

El centro acepta DOS formatos de reporte (texto UDP, puerto 1234):

1) Formato completo del punto de encuentro (separado por '|'):

       PUNTO|turno|Tn|Cn|Sn|nombre|referencia|detalle
       ENEA|20|T1|C2|S1|Carlos Gomez|Frente a la iglesia|Persona herida

   T = situación (T1..T7), C = cuántas personas (C1..C4, o C0 = sin dato),
   S = dónde ocurre: S1..S5 si el punto está en PUNTOS, o el sector como texto libre ('_' = espacio).
   Por el límite de la consola del radio (255 caracteres con nodo_socket), el final puede llegar cortado:
   referencia y detalle son opcionales y se aceptan incompletos.

2) Formato corto (separado por ';'), con '_' en lugar de espacios:

       tipo;punto;turno;ubicacion;nombre
       S;LaNubia;20;ENA;Prueba_Unica

Lo que no cumple ninguno de los dos se guarda como "mensaje libre" (por ejemplo 'Hola_centro').
"""

PUERTO = 1234  # [T13/T14] puerto UDP acordado con el punto (mesh.py: CENTER_PORT)

# Tipo interno del centro -> (nombre en pantalla, categoría CAP 1.2, prioridad: 1 = más urgente)
TIPOS = {  # [T13] tipo → nombre, categoría CAP 1.2 y prioridad (1 = más urgente)
    "R": ("Rescate", "Rescue", 1),
    "S": ("Salud", "Health", 1),
    "F": ("Incendio", "Fire", 1),
    "I": ("Infraestructura", "Infra", 2),
    "O": ("Otro", "Other", 3),
    "P": ("Seguridad", "Security", 2),
    "B": ("Estoy a salvo", "Safety", 4),
}
TIPO_A_SALVO = "B"

# Opciones del formulario del punto de encuentro (INTERFAZ_PUNTO_ENCUENTRO.md)
SITUACIONES = {   # código del formulario -> (tipo interno, texto que vio el ciudadano) · [T13] códigos T1…T7
    "T1": ("S", "Personas heridas / atención médica"),
    "T2": ("R", "Personas atrapadas / rescate"),
    "T3": ("F", "Incendio / fuga de gas"),
    "T4": ("I", "Daño estructural / vía cerrada"),
    "T5": ("R", "Persona extraviada / búsqueda"),
    "T6": ("O", "Solicitud de agua / albergue / ayuda"),
    "T7": ("P", "Seguridad / Policía"),       # robo, riña, amenaza… (agregado 2026-12-05)
}
CANTIDADES = {
    "C0": "",                       # el punto no preguntó cuántas personas (no se muestra)
    "C1": "1 persona",
    "C2": "2 a 5 personas",
    "C3": "6 a 15 personas",
    "C4": "Más de 15 personas",
}
# Con muchas personas afectadas, el reporte sube un nivel de prioridad (nunca por encima de 1).
CANTIDAD_SUBE_PRIORIDAD = {"C3", "C4"}  # [T13] C3/C4 (6 o más personas) suben un nivel

# Cada punto de encuentro tiene sus propios sectores (S1..S5). Agregar aquí los puntos nuevos.
PUNTOS = {
    "ENEA": {
        "nombre": "Parque de La Enea",
        "sectores": {
            "S1": "Aquí mismo en el Parque de La Enea",
            "S2": "Alrededores del parque / zona comercial",
            "S3": "Sector residencial / vereda La Enea",
            "S4": "Vía principal / acceso Lusitania o Aeropuerto",
            "S5": "Otro sector cercano",
        },
    },
}

# Reportes de prueba: un punto cuyo nombre empieza con PRUEBA (PRUEBA, PRUEBA_PI…) se guarda y se
# responde igual que cualquier otro, pero el panel lo muestra aparte: no suena, no cuenta como
# emergencia sin ver y sus turnos no generan avisos de "turnos que no llegaron".
PREFIJO_PRUEBA = "PRUEBA"


def es_prueba(punto: str) -> bool:
    return str(punto).upper().startswith(PREFIJO_PRUEBA)


LIMITES = {"punto": 20, "ubicacion": 80, "nombre": 35, "referencia": 40, "detalle": 80}
MAX_BYTES = 256  # [T13] mensajes más grandes se rechazan (el punto envía ≤ 180 bytes)


class MensajeInvalido(ValueError):
    """El texto parece un reporte, pero tiene un error. Lleva punto y turno si se pudieron leer."""

    def __init__(self, motivo, punto="", turno=None, separador=";"):
        super().__init__(motivo)
        self.punto, self.turno, self.separador = punto, turno, separador


def texto(valor: str) -> str:
    """Convierte '_' en espacio y limpia espacios sobrantes."""
    return " ".join(valor.replace("_", " ").split())


def _numero(valor, punto, sep):
    try:
        n = int(valor)
        if n < 0:
            raise ValueError
        return n
    except ValueError:
        raise MensajeInvalido(f"turno '{valor}' no es un número válido", punto, None, sep) from None


def _punto_valido(punto, sep):
    if not punto or len(punto) > LIMITES["punto"] or not punto.replace("_", "").replace("-", "").isalnum():
        raise MensajeInvalido("nombre de punto vacío o con caracteres no permitidos", "", None, sep)


def _completar(rep: dict) -> dict:
    for campo, maximo in LIMITES.items():
        if campo in rep and len(rep[campo]) > maximo:
            rep[campo] = rep[campo][:maximo]
    nombre_tipo, categoria, prioridad = TIPOS[rep["tipo"]]
    if rep.get("cantidad_codigo") in CANTIDAD_SUBE_PRIORIDAD:
        prioridad = max(1, prioridad - 1)
    rep.update(nombre_tipo=nombre_tipo, categoria=categoria, prioridad=prioridad)
    for campo in ("situacion", "cantidad", "sector", "referencia", "detalle"):
        rep.setdefault(campo, "")
    return rep


def _formato_barras(crudo: str) -> dict:  # [T13] EL CORAZÓN DEL PROTOCOLO: parte por '|' y valida cada campo
    """PUNTO|turno|Tn|Cn|Sn|nombre|referencia|detalle (los dos últimos pueden faltar o venir cortados)."""
    sep = "|"
    p = [x.strip() for x in crudo.split(sep)]  # [T13] separa los campos por '|'
    if len(p) < 6:
        raise MensajeInvalido(f"tiene {len(p)} campos, se esperaban al menos 6 "
                              "(PUNTO|turno|Tn|Cn|Sn|nombre|referencia|detalle)",
                              p[0] if p else "", None, sep)
    punto = p[0].upper()
    _punto_valido(punto, sep)
    turno = _numero(p[1], punto, sep)
    t, c, s = p[2].upper(), p[3].upper(), p[4]
    if t not in SITUACIONES:
        raise MensajeInvalido(f"situación '{t}' desconocida (use {', '.join(SITUACIONES)})", punto, turno, sep)
    if c not in CANTIDADES:
        raise MensajeInvalido(f"cantidad '{c}' desconocida (use {', '.join(CANTIDADES)})", punto, turno, sep)
    nombre = texto(p[5])
    if not nombre:
        raise MensajeInvalido("falta el nombre", punto, turno, sep)
    referencia = texto(p[6]) if len(p) > 6 else ""
    detalle = texto(sep.join(p[7:])) if len(p) > 7 else ""     # por si el detalle traía '|'
    tipo, situacion = SITUACIONES[t]
    # Sn conocido del punto -> su nombre; si no, el punto mandó el sector como texto libre (con '_').
    sector = PUNTOS.get(punto, {}).get("sectores", {}).get(s.upper(), texto(s))
    ubicacion = sector + (f" — {referencia}" if referencia else "")
    return _completar({
        "formato": "barras", "separador": sep, "punto": punto, "numero": turno, "tipo": tipo,
        "situacion": situacion, "cantidad_codigo": c, "cantidad": CANTIDADES[c], "sector": sector,
        "referencia": referencia, "detalle": detalle, "ubicacion": ubicacion, "nombre": nombre,
    })


def _formato_punto_y_coma(crudo: str) -> dict:
    """tipo;punto;turno;ubicacion;nombre"""
    sep = ";"
    p = [x.strip() for x in crudo.split(sep)]
    if len(p) != 5:
        raise MensajeInvalido(f"tiene {len(p)} campos, se esperaban 5 (tipo;punto;turno;ubicacion;nombre)",
                              p[1] if len(p) > 1 else "", None, sep)
    tipo, punto, turno, ubicacion, nombre = p
    tipo = tipo.upper()
    _punto_valido(punto, sep)
    turno = _numero(turno, punto, sep)
    if tipo not in TIPOS:
        raise MensajeInvalido(f"tipo '{tipo}' desconocido (use {', '.join(TIPOS)})", punto, turno, sep)
    ubicacion = texto(ubicacion)
    if not ubicacion:
        raise MensajeInvalido("falta la ubicación", punto, turno, sep)
    return _completar({
        "formato": "punto_y_coma", "separador": sep, "punto": punto, "numero": turno, "tipo": tipo,
        "ubicacion": ubicacion, "nombre": texto(nombre),
    })


def interpretar(datos: bytes):  # [T13] puerta de entrada: formato '|', ';' o texto libre
    """Devuelve un dict con el reporte, o None si es un mensaje libre.

    Lanza MensajeInvalido si tiene forma de reporte pero algo está mal.
    """
    if len(datos) > MAX_BYTES:
        raise MensajeInvalido(f"mensaje de {len(datos)} bytes (máximo {MAX_BYTES})")
    crudo = datos.decode("utf-8", errors="replace").strip()
    if "|" in crudo:
        return _formato_barras(crudo)
    if ";" in crudo:
        return _formato_punto_y_coma(crudo)
    return None


def radicado(tabla: str, n: int) -> str:  # [T13] radicado CR-0007 (reportes) o AS-0003 (a salvo)
    """Código del centro que se devuelve al punto y se muestra en el panel."""
    return ("AS-" if tabla == "a_salvo" else "CR-") + f"{n:04d}"


def respuesta_ok(rep: dict, codigo: str) -> bytes:  # [T13] arma OK|PUNTO|turno|CR-xxxx
    s = rep["separador"]
    return f"OK{s}{rep['punto']}{s}{rep['numero']}{s}{codigo}".encode()


def respuesta_error(e: MensajeInvalido) -> bytes | None:  # [T13] arma ERR|PUNTO|turno|motivo
    """Solo se responde si se sabe a qué reporte corresponde (punto y turno)."""
    if not e.punto or e.turno is None:
        return None
    s = e.separador
    return f"ERR{s}{e.punto}{s}{e.turno}{s}{str(e).replace(s, ' ')}".encode()
