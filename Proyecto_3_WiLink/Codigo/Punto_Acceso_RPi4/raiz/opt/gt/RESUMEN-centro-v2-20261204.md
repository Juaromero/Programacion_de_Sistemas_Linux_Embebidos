# GT01 "LaNubia" → Centro WILINK v2: resumen final

**Fecha:** 2026-12-04
**Estado:** tareas 1 a 8 completas. La Pi y el centro son compatibles.
**Copia en la Pi:** `/opt/gt/RESUMEN-centro-v2-20261204.md`

---

## 1. Resultado (Tarea 8)

Los 7 reportes de la Pi llegaron al centro y la Pi recibió su radicado:

"Envíos (Pi)" cuenta los `socket_write` que hizo la Pi. "Recepciones (centro)" sale de la base del centro.

| Reporte | Mensaje enviado | Radicado | Envíos (Pi) | Recepciones (centro) |
|---|---|---|---|---|
| NUBIA-000001 | `LANUBIA\|1\|T1\|C0\|Prueba_WiLink\|Sin_nombre\|\|Verificacion_de_enlace_al_centro` | CR-0005 | 2 | 1 (OK tardío) |
| NUBIA-000002 | `LANUBIA\|2\|T2\|C0\|Punto_de_encuentro_WiLink\|Sin_nombre\|\|Prueba_con_el_AP_encendido` | CR-0001 | 1 | 1 |
| NUBIA-000003 | `LANUBIA\|3\|T2\|C0\|Punto_de_encuentro_WiLink\|Sin_nombre\|\|Prueba_con_el_AP_encendido` | CR-0002 | 1 | 1 |
| NUBIA-000004 | `LANUBIA\|4\|T1\|C0\|Casa\|Sin_nombre\|\|Me_mori` | CR-0003 | 1 | 1 |
| NUBIA-000005 | `LANUBIA\|5\|T4\|C0\|Casa_roja\|Sin_nombre\|\|Mori_slsknan` | CR-0004 | 2 | **2** (sin duplicar) |
| NUBIA-000006 | `LANUBIA\|6\|T6\|C0\|Bloque_Y\|Sin_nombre\|\|Pablo_ayuda,_me_estan_robando` | CR-0006 | 4 | 1 (OK tardío) |
| **NUBIA-000007** (celular) | `LANUBIA\|7\|T2\|C0\|Bloque_Y\|Sin_nombre\|\|Me_estan_robando` | **CR-0007** | 2 | 1 (OK tardío) |

### Reporte desde el celular (NUBIA-000007)
- **Origen:** celular Android en `RED-EMERGENCIA-GT01` (192.168.50.81), portal → `POST /api/reports` a las 16:04:03 (hora de la Pi).
- **Centro:** recibió el turno 7 a las **17:29:49 (hora del centro)**, desde `fd12:3456::4e97:a1ff:fe68:d0de`. Le asignó **CR-0007** y aparece como **"sin ver"** en el panel. Hay **una sola recepción**.
- **Pi:**
  - El `OK|LANUBIA|7|CR-0007` del primer envío tardó **más de 20 s** en llegar, así que la Pi lo dio por perdido y reenvió al minuto.
  - **Ese reenvío no llegó al centro.** Lo que leyó la Pi después del reenvío fue el OK tardío del primer envío.
  - El reporte quedó `synced` unos 72 s después de crearse.
- **Portal:** el celular descargó el `app.js` nuevo (la caché pasó a `v2`).

### Lo que quedó comprobado
- **Formato:** el centro acepta el formato del contrato y responde `OK|PUNTO|turno|CR-xxxx`. La Pi detecta esa respuesta.
- **OK tardíos (NUBIA-000001, 000006 y 000007):** el centro recibió **un solo** datagrama de cada uno. Los reintentos de la Pi se perdieron en el enlace, y la Pi confirmó al leer, después de reintentar, el OK que había llegado tarde. Esos reintentos fueron innecesarios: la espera de 20 s es corta para este enlace (ver sección 2).
- **Reenvío sin duplicar (NUBIA-000005):** es el **único** que llegó 2 veces al centro. El centro no lo duplicó y respondió el mismo CR-0004 en las dos recepciones.
- **Prueba manual (Tarea 1, base anterior del centro):** `OK|LANUBIA|900|CR-0011`.

---

## 2. Enlace de radio débil: −93 dBm

- El enlace Wi-SUN entre el punto y el Border Router está en **−93 dBm**, cerca del límite. El ping tarda entre 0,1 y 5,7 s.
- Por eso los datagramas se pierden y las respuestas llegan lentas:
  - 3 reportes (000001, 000006 y 000007) recibieron su OK después de los 20 s de espera.
  - 1 reporte (000005) llegó 2 veces porque se reenvió.
  - Varios reintentos se perdieron en el camino.
- **La Pi lo tolera:**
  - un reporte en vuelo a la vez, con 20 s de espera por la respuesta;
  - reintentos a 1, 2, 4, 8 y 10 min, para siempre;
  - el texto se reenvía idéntico, así que el centro no duplica.
- **Consecuencia:** en el peor caso, un reporte puede tardar varios minutos en confirmarse. Mientras tanto queda guardado en la Pi y el portal muestra "Enviado… esperando confirmación".
- **Recomendación (no se hizo nada):** mejorar el enlace es lo que más acortaría los tiempos. Por ejemplo: subir o despejar la antena del radio de la Pi, reubicar el nodo o poner un nodo repetidor (FFN) intermedio.

---

## 3. Reloj de la Pi: atrasado unos 85 minutos

- **Medido con NUBIA-000007:** la Pi lo creó a las 16:04:03 y el centro lo recibió a las 17:29:49. Son ~85,8 min de diferencia.
- **Causa:** la Pi no tiene RTC ni Internet (`System clock synchronized: no`; NTP no alcanza ningún servidor).
- **No afecta la entrega:** el mensaje no lleva hora. El centro usa su propia hora de recepción, y los reintentos usan siempre el mismo reloj de la Pi.
- **Sí afecta la base de la Pi:** `created_at`, `updated_at` y `confirmed_at` están ~85 min atrás respecto al centro. Cuidado al cruzar horas entre ambos.
- **No se cambió.** Dos opciones:
  - a mano: `sudo date -s "AAAA-MM-DD HH:MM:SS"`, que se pierde al apagar;
  - mejor: darle a la Pi una fuente NTP alcanzable por `eth0`, por ejemplo el PC del centro con chrony.

---

## 4. Archivos cambiados en la Pi

| Archivo | Cambio | Respaldo |
|---|---|---|
| `/opt/gt/app/mesh.py` | Ver 4.1. | `mesh.py.bak-20261204` (original) y `.tarea2-`, `.tarea3-`, `.tarea4-20261204` (intermedios) |
| `/opt/gt/app/main.py` | Estado `rejected` → `rechazado`. Los rechazados no cuentan como "en cola". `/api/stats` trae `rejected`. `resuelto` ya no llena `confirmed_at`. | `main.py.bak-20261204` |
| `/var/www/gt/app.js` | Muestra "rechazado" en el celular y el motivo en el panel. | `app.js.bak-20261204` |
| `/var/www/gt/sw.js` | Caché `gt-shell-v1` → `v2`, para que los celulares bajen el `app.js` nuevo. | `sw.js.bak-20261204` |
| `/opt/gt/tools/mesh_sim.py` | Imita el firmware real (`[Socket created: N]`, prompt `> `) y el centro v2 (`OK`/`ERR`, sin duplicar). | `mesh_sim.py.bak-20261204` |
| `/opt/gt/tools/mesh-selftest.sh` | Corre **aislada** (base, backend en :18000 y registro propios en `/tmp`). Antes usaba la base, el backend y el radio reales. Falla si no hay confirmación. 26/26 OK. | `mesh-selftest.sh.bak-20261204` |
| `/opt/gt/data/gt.db` | Columna nueva `reports.payload` (la crea `mesh.py`). Tarea 6: 6 reportes reencolados. | `gt.db.bak-20261204` (inicio) y `gt.db.bak-pretarea8` (antes de reencolar) |
| `/opt/gt/data/mesh-sockets.json` | **Nuevo.** Sockets abiertos por la Pi y socket servidor del radio (protegido). | — |

### 4.1 `mesh.py`
- **Tarea 2: mensaje.**
  - Formato `PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle`.
  - Tipo → situación: S→T1, R→T2, F→T3, I→T4, B→T5, O u otro→T6.
  - Siempre `C0`. Si faltan sector o nombre, van `Sin_sector` y `Sin_nombre`.
  - Texto en ASCII, sin `| ; "` ni caracteres de control, con los espacios convertidos en `_`.
  - Topes: 180 bytes en total, sector de 60 caracteres y nombre de 35.
  - El texto se guarda en `payload` y se reenvía idéntico.
  - `CENTER_IP` por defecto: `fd12:3456::b635:22ff:fe98:2361`. La dirección vieja `…da7a…` ya no aparece en ningún archivo.
- **Tarea 3: respuestas.**
  - `OK|LANUBIA|n|CR-xxxx` pasa el reporte a `synced` (con `remote_id` y `confirmed_at`).
  - `ERR|LANUBIA|n|motivo` lo pasa a `rejected`, que no se reintenta.
  - Las líneas se reconocen solo al inicio, así que el eco del propio envío nunca cuenta.
  - También se lee lo que llega entre comandos, que antes se descartaba.
- **Tarea 4: sockets.**
  - Se reconoce `[Socket created: N]`.
  - Cada socket propio se anota en `mesh-sockets.json`. Al arrancar, primero se cierran los que quedaron de antes.
  - El servidor UDP del radio nunca se cierra.
  - Ya no hay barrido de 1 a 160.
  - Si el radio dice `invalid socket`, se abre otro.
- **Tarea 5: reintentos.**
  - Un reporte en vuelo a la vez, con 20 s de espera (`GT_MESH_ACK_WAIT`).
  - Sin respuesta: 1, 2, 4, 8 y 10 min, para siempre.
  - Se alterna entre reportes nuevos y reintentos.
  - `MAX_ATTEMPTS` solo cambia la etiqueta.

---

## 5. Cómo revertir

```bash
sudo systemctl stop gt-mesh
cd /opt/gt/app   && sudo cp mesh.py.bak-20261204 mesh.py && sudo cp main.py.bak-20261204 main.py
cd /var/www/gt   && sudo cp app.js.bak-20261204 app.js && sudo cp sw.js.bak-20261204 sw.js
cd /opt/gt/tools && sudo cp mesh_sim.py.bak-20261204 mesh_sim.py && sudo cp mesh-selftest.sh.bak-20261204 mesh-selftest.sh
sudo systemctl restart gt-backend && sudo systemctl start gt-mesh
```
- **Columna `payload`:** no hace falta quitarla; el código viejo la ignora.
- **Volver a una tarea intermedia:** copia el `mesh.py.tareaN-20261204` que corresponda.
- **Advertencia:** con el código viejo, la Pi vuelve a mandar JSON y el centro no responde.

---

## 6. Otros cambios hechos hoy (fuera del documento del centro)
- **Wi-Fi abierto:** `RED-EMERGENCIA-GT01` está **abierta**, sin contraseña, a pedido del usuario. El respaldo WPA2 está en `/etc/hostapd/hostapd.conf.bak-wpa2`.

## 7. Pendientes conocidos (no se tocaron)
- **Contador de clientes:** `main.py` consulta `iw dev SoftAp0` y la interfaz es `wlan0`, así que el panel muestra los clientes del AP como "—".
- **Variable sin uso:** `GT_MESH_ACK_TIMEOUT=45` sigue en `/etc/gt/gt.env`. Ahora la espera es `GT_MESH_ACK_WAIT` (20 s por defecto).
- **Rotación de sockets:** con la cola vacía, `gt-mesh` cierra y abre su socket cada ~2 min (`GT_MESH_REOPEN_AFTER=25` ciclos). Es inofensivo, pero llena el log.
- **Contraseñas iniciales:** siguen las de `admin` y `organismo` del prototipo. Con la red abierta conviene cambiarlas.
