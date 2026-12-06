# GT01 "LaNubia" → Centro WILINK v2: resumen final

**Fecha:** 2026-12-04
**Estado:** tareas 1 a 8 completas. La Pi y el centro son compatibles.
**Corregido:** 2026-12-05, con los datos del centro (recepciones por reporte) y los cambios hechos en la Pi después de la Tarea 8 (secciones 1, 2, 4.1 y 7, y la sección 2.1 nueva).
**Copia en la Pi:** `/opt/gt/RESUMEN-centro-v2-20261204.md`

---

## 1. Resultado (Tarea 8)

Los 7 reportes de la Pi llegaron al centro y la Pi recibió su radicado:

| Reporte | Mensaje enviado | Radicado | Intentos (Pi) | Recepciones (centro) |
|---|---|---|---|---|
| NUBIA-000001 | `LANUBIA\|1\|T1\|C0\|Prueba_WiLink\|Sin_nombre\|\|Verificacion_de_enlace_al_centro` | CR-0005 | 2 | 1 |
| NUBIA-000002 | `LANUBIA\|2\|T2\|C0\|Punto_de_encuentro_WiLink\|Sin_nombre\|\|Prueba_con_el_AP_encendido` | CR-0001 | 1 | 1 |
| NUBIA-000003 | `LANUBIA\|3\|T2\|C0\|Punto_de_encuentro_WiLink\|Sin_nombre\|\|Prueba_con_el_AP_encendido` | CR-0002 | 1 | 1 |
| NUBIA-000004 | `LANUBIA\|4\|T1\|C0\|Casa\|Sin_nombre\|\|Me_mori` | CR-0003 | 1 | 1 |
| NUBIA-000005 | `LANUBIA\|5\|T4\|C0\|Casa_roja\|Sin_nombre\|\|Mori_slsknan` | CR-0004 | 2 | **2** |
| NUBIA-000006 | `LANUBIA\|6\|T6\|C0\|Bloque_Y\|Sin_nombre\|\|Pablo_ayuda,_me_estan_robando` | CR-0006 | 4 | 1 |
| **NUBIA-000007** (celular) | `LANUBIA\|7\|T2\|C0\|Bloque_Y\|Sin_nombre\|\|Me_estan_robando` | **CR-0007** | 2 | 1 |

"Recepciones (centro)" es cuántas veces llegó ese datagrama al centro (columna `recepciones` de su base).
Cuando es menor que los intentos de la Pi, los envíos que faltan se perdieron por radio o
la respuesta del centro llegó tarde (ver abajo).

### Reporte desde el celular (NUBIA-000007)
- **Origen:** celular Android en `RED-EMERGENCIA-GT01` (192.168.50.81), portal → `POST /api/reports` a las 16:04:03 (hora de la Pi).
- **Centro:** recibió el turno 7 a las **17:29:49 (hora del centro)**, desde `fd12:3456::4e97:a1ff:fe68:d0de`, **en el primer datagrama**. Le asignó **CR-0007** y aparece como **"sin ver"** en el panel.
- **Pi:**
  - Envió el 1.er intento y no vio respuesta en 20 s.
  - Reenvió el mismo texto al minuto. **Ese reintento nunca llegó al centro** (CR-0007 tiene 1 sola recepción).
  - El `OK|LANUBIA|7|CR-0007` que la Pi leyó era la respuesta **tardía del 1.er envío**: tardó más de 20 s por radio.
  - El reporte quedó `synced` unos 72 s después de crearse.
- **Portal:** el celular descargó el `app.js` nuevo (la caché pasó a `v2`).

### Lo que quedó comprobado
- **Formato:** el centro acepta el formato del contrato y responde `OK|PUNTO|turno|CR-xxxx`. La Pi detecta esa respuesta.
- **Reintentos seguros:**
  - **NUBIA-000005** es el único que llegó **2 veces** al centro. El centro ya lo había guardado con el 1.er datagrama (por eso CR-0004 es menor que el CR-0005 de 000001) y al reintento le devolvió el mismo radicado, sin duplicar.
- **Un solo datagrama en el centro** para NUBIA-000001, 000006 y 000007; los demás intentos de la Pi se perdieron por radio:
  - **000007:** llegó con el 1.er envío; el reintento se perdió y el `OK` que leyó la Pi fue la respuesta **tardía** (más de 20 s) del 1.er envío.
  - **000006:** los 3 primeros envíos no llegaron; llegó el 4.º.
  - **000001:** se perdió uno de los dos envíos (con los datos no se sabe cuál).
  - Como hubo respuestas que llegaron después de 20 s, la espera se subió a 40 s (sección 4.1).
- **Paquetes perdidos:** NUBIA-000006 necesitó 4 intentos: los 3 primeros no llegaron al centro. Los reintentos (1, 2, 4… min) recuperaron todo.
- **Prueba manual (Tarea 1, base anterior del centro):** `OK|LANUBIA|900|CR-0011`.

---

## 2. Enlace de radio débil: −93 dBm

- El enlace Wi-SUN entre el punto y el Border Router está en **−93 dBm**, cerca del límite. El ping tarda entre 0,1 y 5,7 s.
- Por eso se perdieron varios datagramas o respuestas: 7 de los 14 envíos de hoy necesitaron reintento.
- **La Pi lo tolera:**
  - un reporte en vuelo a la vez, con **40 s** de espera por la respuesta (antes 20 s);
  - reintentos a 1, 2, 4, 8 y 10 min, para siempre;
  - el texto se reenvía idéntico, así que el centro no duplica.
- **Consecuencia:** en el peor caso, un reporte puede tardar varios minutos en confirmarse. Mientras tanto queda guardado en la Pi y el portal muestra "Enviado… esperando confirmación".
- **Recomendación:** mejorar el enlace es lo que más acortaría los tiempos. Por ejemplo: subir o despejar la antena del radio de la Pi, reubicar el nodo o poner un nodo repetidor (FFN) intermedio. Ver 2.1.

### 2.1 Intento de usar el repetidor d0df (2026-12-04, tarde)

- **Repetidor movido:** d0df (Repetidor 1) se acercó al punto. Desde el centro pasó de −17 dBm a **−67/−73 dBm**, con ping 5/5 (~150 ms).
- **Reconexión del radio del punto** (gt-mesh detenido, consola por `picocom`):
  - El firmware no tiene un reinicio del radio. `wisun reset` **borra la configuración** y no se usó.
  - Se hizo `wisun disconnect` (16:37:19, hora de la Pi) y `wisun join_fan11` (16:37:25).
  - `Acquire PAN Config (3)` → `Configure Routing (4)` → **`Operational (5)` en ~108 s** (entre 82 y 108 s).
- **Resultado:** el radio **volvió a escoger al centro** (`…b635:22ff:fe98:2361`) como padre, no a d0df.
  - El firmware no muestra vecinos ni RSL: solo `ip_address_primary_parent`. No se sabe si oye a d0df.
  - Wi-SUN elige el camino más barato hasta el centro. El enlace directo, aunque débil, le sigue ganando al camino de 2 saltos por d0df.
- **Después de la reconexión**, desde el centro: punto en −91/−96 dBm, ping **5/5 sin pérdidas, ~2,3 s**.
- **Opciones pendientes, de menor a mayor impacto:**
  1. Acercar más d0df al punto (pocos metros, con línea de vista al centro). Sin tocar configuración.
  2. Prueba de diagnóstico con `wisun mac_deny` de la MAC del centro, **sin `save`**, para obligar al radio a buscar otro padre. El punto queda sin red unos 2 min.
  3. Subir la sensibilidad mínima del radio en el firmware (`sl_wisun_set_phy_sensitivity`). Requiere recompilar y reflashear el radio de la Pi, y si d0df cae, el punto ya no podría hablar directo con el centro.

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
| `/opt/gt/app/mesh.py` | Ver 4.1. | `mesh.py.bak-20261204` (original), `.tarea2-`, `.tarea3-`, `.tarea4-20261204` (intermedios) y `mesh.py.pre-tipoB-20261204` (antes de quitar B) |
| `/etc/gt/gt.env` | `GT_MESH_ACK_TIMEOUT=45` → `GT_MESH_ACK_WAIT=40` y comentario de reintentos actualizado. | `gt.env.bak-20261204` (root:gt 640) |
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
  - Tipo → situación: S→T1, R→T2, F→T3, I→T4, O u otro→T6.
  - **La entrada B→T5 se quitó** después de la Tarea 8 (respaldo `mesh.py.pre-tipoB-20261204`). El portal no tiene tipo B, y en el centro `B` significa "a salvo". B o cualquier tipo desconocido va a T6.
  - F→T3 sigue en el código, aunque el portal tampoco tiene la opción F.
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
  - Un reporte en vuelo a la vez, con **40 s** de espera (`GT_MESH_ACK_WAIT=40` en `gt.env`; respaldo `gt.env.bak-20261204`). Activo desde que gt-mesh arrancó a las 16:39:37 (hora de la Pi).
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
- **Espera de 40 s:** `sudo cp /etc/gt/gt.env.bak-20261204 /etc/gt/gt.env` (conserva permisos root:gt 640) y reiniciar gt-mesh.
- **Columna `payload`:** no hace falta quitarla; el código viejo la ignora.
- **Volver a una tarea intermedia:** copia el `mesh.py.tareaN-20261204` que corresponda.
- **Advertencia:** con el código viejo, la Pi vuelve a mandar JSON y el centro no responde.

---

## 6. Otros cambios hechos hoy (fuera del documento del centro)
- **Wi-Fi abierto:** `RED-EMERGENCIA-GT01` está **abierta**, sin contraseña, a pedido del usuario. El respaldo WPA2 está en `/etc/hostapd/hostapd.conf.bak-wpa2`.

## 7. Pendientes conocidos (no se tocaron)
- **Contador de clientes:** `main.py` consulta `iw dev SoftAp0` y la interfaz es `wlan0`, así que el panel muestra los clientes del AP como "—".
- ~~**Variable sin uso:** `GT_MESH_ACK_TIMEOUT=45`~~ — **resuelto:** se reemplazó por `GT_MESH_ACK_WAIT=40` en `/etc/gt/gt.env`.
- **Rotación de sockets:** con la cola vacía, `gt-mesh` cierra y abre su socket cada ~2 min (`GT_MESH_REOPEN_AFTER=25` ciclos). Es inofensivo, pero llena el log.
- **Contraseñas iniciales:** siguen las de `admin` y `organismo` del prototipo. Con la red abierta conviene cambiarlas.
