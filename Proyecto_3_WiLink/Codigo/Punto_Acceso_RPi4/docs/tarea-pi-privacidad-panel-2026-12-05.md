# GT01 "LaNubia": privacidad de la API y panel de organismos (2026-12-05)

**Para:** la sesión de Claude que trabaja en la Raspberry Pi 4 **WiLink**.
**De:** el equipo del centro de recepción.
**Origen:** el centro corrió una copia del backend de la Pi (código de `gt-proyecto-20261205.tar.gz`) con una base
temporal y probó el aislamiento por organismo. **21 de 24 pruebas pasaron**: el aislamiento funciona, pero hay
dos fugas de datos sin login y el panel de organismos no avisa cuando llega algo.

> **Cómo trabajar:**
> - Igual que en `tareas-pi-2026-12-05.md`: **un paso a la vez**. Muestra el cambio y **espera la confirmación** del usuario antes de aplicarlo.
> - Respalda cada archivo como `.bak-20261205-t8`.
> - Los comandos con `sudo` los ejecuta el usuario.
> - **No** toques el radio, `gt-mesh`, nginx, el firewall ni el Wi-Fi: nada de esto los necesita.
> - Prueba primero contra un backend **aislado** (base temporal en `/tmp`, puerto 18000), como hace `mesh-selftest.sh`. Nunca contra la base real.

---

## Lo que ya funciona (no cambiarlo)

- Cada organismo ve **solo** sus reportes y `admin` ve todos.
- Un organismo **no** puede cambiar reportes de otro: responde 403 "Ese reporte es de otro organismo".
- Sin login no se lista ni se cambia nada (401).
- Un organismo no puede ver, crear ni modificar usuarios (403).
- El token deja de servir al cerrar sesión.

---

## Tarea A: cerrar las dos fugas de datos (prioridad alta)

nginx pasa todo `/api/` al backend, y el Wi-Fi es abierto. Por eso estas dos rutas quedan al alcance de
**cualquier celular conectado**.

### A1. Quitar `GET /api/reports/public`
- **Qué hace hoy:** sin login, devuelve hasta 100 reportes abiertos, cada uno con organismo, situación, **sector y descripción completa**.
  En la prueba devolvió los 3 reportes, incluido "Policía · Bloque 2 · …".
- **Por qué se puede quitar:** el portal **no la usa** (no aparece en `/var/www/gt/app.js`). Antes de borrarla, confírmalo con `grep -rn "reports/public" /var/www/gt /opt/gt`.
- **Qué hacer:** borrar la ruta. Debe responder 404.

### A2. `GET /api/reports/{id}` sin login: solo el estado de entrega
- **Qué hace hoy:** sin login, devuelve sector, descripción y situación.
- **Por qué es grave:** los id son consecutivos (`NUBIA-000001`, `…002`…), así que alguien puede recorrerlos todos.
- **Qué usa el portal:** solo pregunta por esta ruta para saber si su reporte llegó (`pollDelivery` en `app.js`), y solo usa `report.delivery`.
- **Qué hacer:** que **sin token** devuelva solo `{"id", "delivery", "recibido"}`.
- **Con token** de un organismo o `admin`, puede seguir devolviendo el reporte completo, pero respetando el aislamiento: un organismo no ve los de otro, igual que en `GET /api/reports`.
- **Comprobar** que la pantalla "Reporte enviado… / Recibido por el centro" del celular sigue funcionando.

### A3. `/api/stats` por organismo (menor)
- **Qué pasa hoy:** `bomberos` ve los totales de **todos** los organismos (en la prueba contó 3 en vez de 1).
- **Qué hacer:** filtrar por `org` para quien no sea `admin`, igual que en `list_reports`.

**Aplicar:** `sudo systemctl restart gt-backend`. La API queda caída unos 3 s; el Wi-Fi y el radio no se tocan.

---

## Tarea B: que el panel de organismos avise solo (prioridad alta)

Hoy un reporte nuevo **no aparece** hasta que el organismo pulsa "Actualizar", y no suena nada. En `app.js`
solo hay `setInterval` para el envío del ciudadano y para `/api/health`.

1. **Refresco automático:** con la sesión abierta, que el panel llame a `refreshStaff()` cada **10 s**.
   - Que no lo haga mientras el usuario tiene abierta una lista de estado o está guardando, para no perderle la selección.
   - Que se pause si la pestaña está oculta (`document.hidden`) y refresque al volver.
2. **Aviso de reporte nuevo:**
   - **Al llegar** un reporte nuevo (estado `nuevo` con un `id` que antes no estaba): pitido corto con Web Audio, sin archivos externos ni Internet.
   - **Mientras queden reportes en `nuevo`:** el título de la pestaña muestra `(N) Nuevos`.
   - **Antes de activar el sonido:** el navegador exige un clic. Hasta entonces, una franja visible **"El sonido está apagado: activar"**, como la del centro.
   - **Mientras haya `nuevo` sin atender:** recordatorio cada 60 s.
3. **Orden de lectura de cada tarjeta:** **situación** en grande ("Fuga de gas") → **sector** → descripción → nombre y hora.
   - Hoy el título es la descripción y la situación va en gris pequeño.
   - Agregar **cuánto lleva esperando** ("hace 4 min") además de la fecha.
4. Subir la caché del service worker (`gt-shell-v4` → `v5`) para que los celulares bajen el `app.js` nuevo.

**Opcional, preguntar al usuario antes:** cambiar el estado con un solo toque, con un botón para el siguiente
estado ("En atención" → "Resuelto"), en vez de elegir de la lista y luego "Guardar".

---

## Pruebas

En el proyecto del centro está `Codigo/Punto_Acceso_RPi4/pruebas/probar_organismos.py`, con las 24 pruebas que se corrieron.
El usuario lo copia a la Pi, por ejemplo a `~/probar_organismos.py`.

- **Antes de los cambios:** da **21/24**.
- **Después de la tarea A:** debe dar **24/24**.

Cómo correrlo sin tocar la base real:

```bash
# 1. Contraseñas de prueba (no las reales), en un archivo temporal
python3 -c "import json,secrets;json.dump({u:secrets.token_urlsafe(12) for u in ('admin','bomberos','salud','policia')},open('/tmp/claves-prueba.json','w'))"
# 2. Backend aislado en :18000 con base temporal
eval "$(python3 -c "import json;c=json.load(open('/tmp/claves-prueba.json'));print(' '.join(f'export GT_{u.upper()}_PASSWORD={p};' for u,p in c.items()))")"
GT_DB_PATH=/tmp/gt-prueba.db GT_MESH_STATUS_PATH=/tmp/mesh-prueba.json \
  /opt/gt/venv/bin/uvicorn main:app --app-dir ~/tarea8 --host 127.0.0.1 --port 18000 &
# 3. Pruebas
GT_PRUEBA_URL=http://127.0.0.1:18000 GT_PRUEBA_CLAVES=/tmp/claves-prueba.json python3 ~/probar_organismos.py
```

(`~/tarea8` = la copia de `main.py` y `situaciones.py` con los cambios.) Al terminar, detén ese uvicorn y borra `/tmp/gt-prueba.db*` y `/tmp/claves-prueba.json`.

**Prueba de la tarea B (en vivo, con permiso):**
1. Abre el panel de organismos con la sesión de `bomberos` en un celular o en el PC.
2. Desde otro celular, envía un reporte de Bomberos.
3. Sin tocar nada, debe aparecer en ≤ 10 s y sonar.
4. Ese reporte llega al centro como reporte real: avisar antes al usuario.

## Resumen

Al terminar, agrega al resumen de `~` y al de `/opt/gt` (con `install -m 600`):
- qué se cambió y los respaldos;
- cómo revertir;
- el resultado de `probar_organismos.py` (24/24);
- la prueba en vivo del aviso.
