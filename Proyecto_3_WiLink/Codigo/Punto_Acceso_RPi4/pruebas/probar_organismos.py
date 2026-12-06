"""Pruebas del aislamiento por organismo y de la privacidad del backend de la Pi.

SOLO contra un backend AISLADO (base temporal), nunca contra el real: crea reportes de prueba.
Uso:
    GT_PRUEBA_URL=http://127.0.0.1:18000 GT_PRUEBA_CLAVES=/tmp/claves-prueba.json python3 probar_organismos.py

claves-prueba.json = {"admin": "...", "bomberos": "...", "salud": "...", "policia": "..."}: las mismas
contraseñas de prueba con las que se arrancó ese backend (GT_ADMIN_PASSWORD, GT_BOMBEROS_PASSWORD…).
Resultado esperado después de corregir: 24/24 OK.
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("GT_PRUEBA_URL", "http://127.0.0.1:18000")
CLAVES = json.load(open(os.environ.get("GT_PRUEBA_CLAVES", os.path.join(os.path.dirname(__file__), "claves-prueba.json"))))
resultados = []


def pedir(metodo, ruta, cuerpo=None, token=None, ip="192.168.50.60"):
    h = {"Content-Type": "application/json", "X-Real-IP": ip}
    if token:
        h["Authorization"] = f"Bearer {token}"
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(BASE + ruta, data=datos, headers=h, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except Exception:
            return e.code, None


def comprobar(nombre, ok, detalle=""):
    resultados.append((ok, nombre, detalle))


# 1. Reportes ciudadanos, uno por organismo (cada uno desde otra IP para no tocar el límite)
orgs = {o["id"]: o for o in pedir("GET", "/api/orgs")[1]["orgs"]} if isinstance(pedir("GET", "/api/orgs")[1], dict) \
    else {o["id"]: o for o in pedir("GET", "/api/orgs")[1]}
ids = {}
for i, org in enumerate(("bomberos", "salud", "policia")):
    sit = orgs[org]["situaciones"][0]
    sit = sit["id"] if isinstance(sit, dict) else sit
    st, r = pedir("POST", "/api/reports", {"org": org, "situacion": sit, "sector": f"Bloque {i}",
                                           "reporter_name": f"Vecino {org}", "contact": "3001234567",
                                           "descripcion": f"Prueba de aislamiento para {org}"},
                  ip=f"192.168.50.{70 + i}")
    ids[org] = r.get("id") if isinstance(r, dict) else None
    comprobar(f"ciudadano crea reporte de {org}", st == 201, f"{st} {ids[org]}")

# 2. Login de cada usuario
tok = {}
for u, clave in CLAVES.items():
    st, r = pedir("POST", "/api/auth/login", {"username": u, "password": clave}, ip="192.168.50.90")
    tok[u] = (r or {}).get("token")
    comprobar(f"login {u}", st == 200 and bool(tok[u]), str(st))

# 3. Cada organismo ve solo lo suyo; admin ve todo
for u in ("bomberos", "salud", "policia"):
    st, lista = pedir("GET", "/api/reports", token=tok[u])
    vistos = sorted({x["org"] for x in lista}) if st == 200 else []
    comprobar(f"{u} solo ve sus reportes", st == 200 and vistos == [u], f"ve: {vistos}")
st, lista = pedir("GET", "/api/reports", token=tok["admin"])
comprobar("admin ve los de todos", st == 200 and sorted({x["org"] for x in lista}) == ["bomberos", "policia", "salud"],
          f"ve: {sorted({x['org'] for x in lista})}")

# 4. Cambiar estado: el propio sí, el ajeno no; admin cualquiera
st, _ = pedir("PATCH", f"/api/reports/{ids['bomberos']}", {"status": "en_atencion"}, token=tok["bomberos"])
comprobar("bomberos cambia el estado de SU reporte", st == 200, str(st))
st, r = pedir("PATCH", f"/api/reports/{ids['policia']}", {"status": "cerrado"}, token=tok["bomberos"])
comprobar("bomberos NO puede cambiar uno de policía", st == 403, f"{st} {r}")
st, _ = pedir("PATCH", f"/api/reports/{ids['salud']}", {"status": "resuelto"}, token=tok["admin"])
comprobar("admin cambia uno de salud", st == 200, str(st))
st, _ = pedir("PATCH", f"/api/reports/{ids['salud']}", {"status": "borrado"}, token=tok["admin"])
comprobar("estado inválido rechazado", st == 422, str(st))

# 5. Sin login / sin permiso
st, _ = pedir("GET", "/api/reports")
comprobar("lista de reportes sin login → 401", st == 401, str(st))
st, _ = pedir("PATCH", f"/api/reports/{ids['salud']}", {"status": "cerrado"})
comprobar("cambiar estado sin login → 401", st == 401, str(st))
st, _ = pedir("GET", "/api/users", token=tok["bomberos"])
comprobar("organismo NO ve usuarios → 403", st == 403, str(st))
st, _ = pedir("PATCH", "/api/users/bomberos", {"org": "policia"}, token=tok["bomberos"])
comprobar("organismo NO puede cambiarse de organismo → 403", st == 403, str(st))
st, _ = pedir("POST", "/api/users", {"username": "intruso", "password": "x" * 12, "role": "admin"}, token=tok["policia"])
comprobar("organismo NO puede crear usuarios → 403", st == 403, str(st))

# 6. Fugas de datos sin login
st, pub = pedir("GET", "/api/reports/public")
campos = sorted(pub[0].keys()) if st == 200 and pub else []
comprobar("lista PÚBLICA sin login no expone reportes",
          not (st == 200 and pub), f"{st}: {len(pub or [])} reportes; ej.: {[(p['organismo'], p['sector'], p['descripcion']) for p in (pub or [])][:3]}")
st, uno = pedir("GET", "/api/reports/" + (ids["policia"] or "x"))
comprobar("reporte por id sin login no expone la descripción",
          not (st == 200 and uno and uno.get("descripcion")), f"{st}: sector={uno and uno.get('sector')}, descripcion={uno and uno.get('descripcion')!r}")
st, s = pedir("GET", "/api/stats", token=tok["bomberos"])
total = sum((s or {}).get("by_status", {}).values()) if st == 200 else None
comprobar("estadísticas de bomberos cuentan solo lo suyo", st == 200 and total == 1, f"{st}: cuenta {total} reportes (hay 3, 1 de bomberos)")

# 7. Cerrar sesión invalida el token
pedir("POST", "/api/auth/logout", token=tok["salud"])
st, _ = pedir("GET", "/api/reports", token=tok["salud"])
comprobar("token de salud deja de servir tras cerrar sesión", st == 401, str(st))

for ok, nombre, det in resultados:
    print(("✔" if ok else "✘"), nombre, f"   [{det}]" if det else "")
ok = sum(o for o, *_ in resultados)
print(f"\n{ok}/{len(resultados)} OK")
raise SystemExit(0 if ok == len(resultados) else 1)
