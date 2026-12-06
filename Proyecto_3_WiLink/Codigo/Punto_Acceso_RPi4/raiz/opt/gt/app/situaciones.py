"""GT - Organismos, situaciones del portal y su codigo Tn del contrato.

Fuente unica para el backend (main.py) y para gt-mesh (mesh.py): el Tn de
cada situacion y el nombre que se antepone al detalle salen de aqui.
"""

# --------------------------------------------------------------------------
# Organismos de recepcion y situaciones tipificadas.
#
# Taxonomia tomada de la linea unica de emergencias 123 (NUSE) de Colombia,
# que despacha en tres ramas: Bomberos y Gestion del Riesgo, CRUE (urgencias
# y emergencias en salud) y Policia Nacional. Las situaciones de cada rama
# son las que esas entidades publican como propias.
#
# `tn` es el codigo que viaja al centro en el mensaje:
#   T1 salud · T2 rescate · T3 incendio/gas · T4 infraestructura · T6 otro ·
#   T7 seguridad / policia (desde 2026-12-05)
# --------------------------------------------------------------------------
ORGS = {
    "bomberos": {
        "nombre": "Bomberos y Gestion del Riesgo",
        "corto": "Bomberos",
        "color": "#c62828",
        "tn_defecto": "T3",
    },
    "salud": {
        "nombre": "CRUE - Urgencias y Emergencias en Salud",
        "corto": "Salud",
        "color": "#1b7a4b",
        "tn_defecto": "T1",
    },
    "policia": {
        "nombre": "Policia Nacional",
        "corto": "Policia",
        "color": "#1d5580",
        "tn_defecto": "T7",
    },
}

SITUACIONES = {
    "bomberos": [
        ("incendio_estructura", "Incendio en vivienda o edificio", "T3"),
        ("incendio_forestal", "Incendio forestal o de vegetacion", "T3"),
        ("incendio_vehiculo", "Incendio de vehiculo", "T3"),
        ("fuga_gas", "Fuga de gas", "T3"),
        ("materiales_peligrosos", "Materiales peligrosos", "T3"),
        ("rescate_vertical", "Persona atrapada en altura", "T2"),
        ("rescate_vehicular", "Persona atrapada en un vehiculo", "T2"),
        ("derrumbe", "Estructura colapsada o en riesgo", "T2"),
        ("rescate_acuatico", "Rescate en agua", "T2"),
        ("inundacion", "Inundacion", "T2"),
        ("arbol_caido", "Arbol caido", "T4"),
        ("riesgo_electrico", "Cable o poste con riesgo electrico", "T4"),
    ],
    "salud": [
        ("inconsciente", "Persona inconsciente", "T1"),
        ("no_respira", "No respira o dificultad para respirar", "T1"),
        ("dolor_pecho", "Dolor en el pecho", "T1"),
        ("herida_arma", "Herida por arma blanca o de fuego", "T1"),
        ("caida_altura", "Caida desde altura", "T1"),
        ("intoxicacion", "Intoxicacion", "T1"),
        ("parto", "Trabajo de parto en curso", "T1"),
        ("transito_herido", "Accidente de transito con heridos", "T1"),
        ("convulsion", "Convulsion o alteracion del comportamiento", "T1"),
    ],
    "policia": [
        ("robo", "Robo en curso", "T7"),
        ("agresion", "Agresion o riña", "T7"),
        ("orden_publico", "Alteracion del orden publico", "T7"),
        ("amenaza", "Amenaza o persona sospechosa", "T7"),
        ("violencia_intrafamiliar", "Violencia intrafamiliar", "T7"),
    ],
}

SITUACION_INDEX = {
    org: {code: (label, tn) for code, label, tn in items}
    for org, items in SITUACIONES.items()
}
