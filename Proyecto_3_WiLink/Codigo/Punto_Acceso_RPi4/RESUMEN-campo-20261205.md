# GT01 "LaNubia" — Resumen de puesta a punto para campo (2026-12-05)

**Equipo:** Raspberry Pi 4 `WiLink` · **AP:** `RED-EMERGENCIA-GT01` (abierta por diseño) · **Plan:** `tareas-pi-2026-12-05.md`
**Estado al cierre (18:08):** AP, portal, firewall, backend y radio Wi-SUN activos. Las 6 tareas y la tarea T7 cerradas.

## Resultado general

| Tarea | Estado | Resultado |
|---|---|---|
| 1 — Enlace Wi-SUN | Cerrada | Radio `Operational`; reportes confirmados por el centro hasta CR-0022 |
| 5 — Firewall antes que el AP | Cerrada | El firewall carga antes de `hostapd`; SSH bloqueado desde el AP |
| 2 — Arranque automático | Cerrada | Tras reiniciar sin cable, el AP y el portal vuelven solos |
| 3 — Límite de reportes | Cerrada | 5 por cliente; 6.º en adelante → 429; IP real del celular verificada |
| 4 — Contraseñas y login | Cerrada | Límite por IP y por usuario + IP, sesiones de 12 h; claves cambiadas: la vieja falla y la nueva entra |
| 6 — Pendientes menores | Cerrada | Texto del portal, respaldo WPA2 en 600, contador de clientes y perfil Redmi13 aplicados; retención y reloj propuestos |
| T7 — Código Seguridad / Policía | Cerrada | Policía → T7, Inundación → T2, situación al inicio del detalle; prueba CR-0022 vista como "Seguridad / Policía" |

## Estado de servicios al cierre

| Servicio | Arranque | Estado |
|---|---|---|
| `gt-ap-boot` | enabled | active |
| `gt-firewall` | enabled | active |
| `hostapd` | disabled (lo levanta `gt-ap-boot`) | active |
| `gt-dnsmasq` | disabled (lo levanta `gt-netup`) | active |
| `gt-backend`, `gt-mesh`, `nginx` | enabled | active |

## Riesgos para campo

- **Contador de tramas Wi-SUN tras reiniciar la Pi.** Si la Pi (y con ella el radio) se reinicia, el radio puede
  quedar bloqueado por el contador de tramas del router de borde: intenta unirse (pasos 1–4) pero no llega a
  `Operational` hasta que se reinicia el router de borde del centro. Observado **una sola vez**, tras el reinicio
  de prueba de las 16:35 del 2026-12-05: el nodo `…68:d0:de` se registró a las 16:49, 66 s después de reiniciar
  el router de borde (−46 dBm, ping 184 ms, sin tramas descartadas). **Mientras tanto los reportes se guardan en
  la Pi pero no salen.**
- **El organismo elegido no llega al centro — resuelto para Policía con T7 (ver tarea T7).** Antes, todas las
  situaciones de Policía (y "Inundación") salían como **T6** ("Solicitud de agua / albergue / ayuda"); ej.: CR-0020.
  Desde las 18:04, Policía sale como **T7** ("Seguridad / Policía"), Inundación como **T2**, y el nombre de la
  situación viaja al inicio del detalle. **Siguen pendientes:** todo sale a **un único destino**
  (`fd12:3456::b635:22ff:fe98:2361` UDP 1234), y el portal le sigue mostrando al ciudadano
  "Reporte enviado a Policía Nacional" aunque no exista un receptor propio de Policía. La prioridad elegida
  tampoco viaja.
- **Reloj sin RTC.** La Pi no tiene reloj de hardware: si arranca en modo AP sin Internet, queda con la hora del
  último apagado (el 2026-12-04 iba ~85 min atrasada). Al cierre la hora es correcta, pero sin sincronizar desde
  el reinicio de las 16:35 (no hay Internet en modo AP). Ver propuesta en la tarea 6.
- **Ventana automática del portal en iOS.** Inconsistente: tras el reinicio, iOS no hizo la verificación en las
  primeras reconexiones y sí en la última. Alternativa en campo: cartel visible con `http://192.168.50.1`.

## Tareas

### Tarea 1 — Enlace Wi-SUN (solo lectura) — cerrada
- Al revisar (15:59) el radio no estaba `Operational`; alternaba `Select PAN` ↔ `Authenticate` desde el arranque de las 15:26.
- **Causa: falla del lado del centro**, no del contador de tramas. El kit del centro se desconectó por USB a las
  14:55 y el router de borde estuvo apagado hasta las 16:01.
- Volvió a `Operational` a las 16:06:54, después de que el centro levantó el router de borde.
- Base de datos: 14 reportes `synced`, ninguno atascado. El centro confirmó los 14 (incluido CR-0014), sin duplicados.
- `wisun get wisun`: FAN 1.1, dominio NA, `Wi-SUN Network`, `chan_plan_id 1`, `phy_mode_id 2`,
  MAC `4c:97:a1:ff:fe:68:d0:de`. No se cambió nada en el radio.

### Tarea 5 — Firewall antes que el AP — cerrada
- **Archivos:**
  - `/opt/gt/tools/gt-ap-mode.sh`: en modo `ap` carga el firewall **antes** de `hostapd`/DHCP y aborta si falla
    (antes solo avisaba, y lo cargaba después).
  - `/etc/systemd/system/gt-firewall.service`: `Before=hostapd.service gt-netup.service gt-dnsmasq.service gt-ap-boot.service`.
- **Respaldos:** `gt-ap-mode.sh.bak-20261205`, `gt-firewall.service.bak-20261205`.
- **Reglas nftables (`/etc/gt/firewall.nft`):** sin cambios.
- **Pruebas:** desde un iPhone en el AP el portal abre; SSH (22) no responde y no llega ninguna conexión a `sshd`.
  El 111 (rpcbind) cae en la misma regla final de descarte.
- **Revertir:** copiar los dos `.bak-20261205` sobre los originales y `sudo systemctl daemon-reload`.

### Tarea 2 — Arranque automático del AP — cerrada
- **Cambio:** `systemctl enable gt-ap-boot gt-firewall`. `hostapd` queda *disabled* a propósito: si arrancara por su
  cuenta subiría antes que el firewall (el 2026-12-04 lo hizo 9 s antes).
- La exigencia de cable en `eth0` no afecta al arranque: `gt-ap-boot` usa `GT_FORCE=1`.
- **Prueba de reinicio sin cable (16:35):** firewall listo 16:35:42 → `hostapd` 16:35:48 → AP y DHCP 16:35:50.
  Portal accesible desde el iPhone. Radio `Operational` a las 16:48:55 (ver riesgo del contador de tramas).
- **Revertir:** `sudo systemctl disable gt-ap-boot gt-firewall`.

### Tarea 3 — Límite de reportes por cliente — cerrada
- **Archivos:**
  - `/etc/nginx/sites-available/gt-portal`: `limit_req` solo para `POST /api/reports` por IP
    (`rate=6r/m`, `burst=4 nodelay`, 429). `GET /api/reports` y `/api/reports/{id}` no se limitan.
    Se usó `burst=4` (no 3) para que pasen 5 envíos seguidos, como pide la prueba.
  - `/opt/gt/app/main.py`: tope de 5 reportes por 10 min por IP (leída de `X-Real-IP`), 429 con
    `Retry-After`. Solo cuentan reportes guardados. Configurable con `GT_REPORT_LIMIT` / `GT_REPORT_WINDOW_S`.
    El contador vive en memoria: se reinicia si se reinicia `gt-backend`.
  - `/var/www/gt/app.js`: ante 429 muestra "Ya enviaste varios reportes. Espera unos minutos; los anteriores siguen en camino."
  - `/var/www/gt/sw.js`: caché `gt-shell-v2` → `gt-shell-v3`.
- **Respaldos:** los cuatro archivos con sufijo `.bak-20261205`.
- **Prueba de límite (16:59, desde la Pi):** envíos 1–5 → 201 (NUBIA-000015 a 000019, Policía, T6, baja,
  `Prueba_limite`); 6–7 → 429 de nginx; 8.º a los 11 s → 429 del backend (`Retry-After: 580`).
  Los 5 confirmados por el centro: **CR-0015 a CR-0019**, recibidos entre 16:59:37 y 17:00:21, cada uno al primer intento.
- **Prueba de IP real (17:02, iPhone `192.168.50.95`):** NUBIA-000020 aceptado (201) mientras la IP de la Pi
  seguía sin cupo en el backend → el backend separa por la IP del celular, no por `127.0.0.1`.
  Confirmado por el centro como **CR-0020**, con detalle "Prueba IP". En el portal se eligió Policía /
  "Robo en curso", pero la situación no viaja por radio (ver riesgos).
- **Revertir:** copiar los cuatro `.bak-20261205` sobre los originales, `sudo systemctl reload nginx` y
  `sudo systemctl restart gt-backend`.

### Tarea 4 — Contraseñas y límite de intentos de login — cerrada
- **Archivos:**
  - `/opt/gt/app/main.py`:
    - Límite de login: tras 5 fallos en 15 min **por IP** o **por usuario + IP** → 429
      "Demasiados intentos fallidos…". Un celular no puede bloquear a un organismo en los demás.
      Mismo mensaje y mismo tiempo de respuesta exista o no el usuario.
    - Sesiones de 12 h: tokens más viejos → 401; las vencidas se borran en el siguiente login.
    - Límites de reportes y de login unificados en `RateWindow` (comportamiento de la tarea 3 sin cambios).
    - Configurable: `GT_LOGIN_MAX_FAILS`, `GT_LOGIN_WINDOW_S`, `GT_SESSION_HOURS`.
  - `/opt/gt/tools/cambiar_claves.py` (nuevo): pide las 4 contraseñas con `getpass`, guarda solo sal + hash
    (mismo PBKDF2 que el backend) y cierra todas las sesiones. Uso:
    `sudo -u gt /opt/gt/venv/bin/python /opt/gt/tools/cambiar_claves.py`
- **Instalado:** `main.py` versión final de la tarea 4 (`grep -c RateWindow` → 3; idéntico a `~/tarea4/main.py`).
- **Respaldo:** `main.py.bak-20261205-t4` contiene la versión de la tarea 3 (`grep -c RateWindow` → 0). Al ejecutar
  `aplicar.sh` dos veces, la segunda pisó este respaldo; se repuso a mano desde `~/tarea3/main.py`.
- **Pruebas (base temporal):** 5 fallos → 401, 6.º → 429; `bomberos` bloqueado desde una IP entra desde otra con
  la clave correcta; sesión de más de 12 h → 401; tras cambiar claves, la vieja → 401 y la nueva → 200.
- **Contraseñas cambiadas** con `cambiar_claves.py` (17:26). **Prueba en el panel (17:34, iPhone `192.168.50.95`):** 2 intentos → 401 (clave vieja), luego 200 (clave nueva) y `/api/me` 200.
- **Revertir:** `sudo cp -a /opt/gt/app/main.py.bak-20261205-t4 /opt/gt/app/main.py && sudo systemctl restart gt-backend`.
  (Las contraseñas no vuelven atrás al revertir el código.)

- **Credenciales del panel:** en `~/claves-wilink.txt` en la Pi (`wilink`, permisos `600`). No se incluyen en
  este resumen. Siguen un mismo patrón: se recomienda cambiarlas por otras distintas y sin patrón.

### Tarea 6 — Pendientes menores — cerrada (retención y reloj quedan como propuestas)
- **Texto del portal (aplicado):** `/var/www/gt/app.js`: "Recibido por el organismo." → "Recibido por el centro." y
  "<Organismo> ya tiene tu reporte." → "El centro de recepción ya tiene tu reporte."; `/var/www/gt/sw.js`: caché
  `gt-shell-v3` → `gt-shell-v4`. Sin reinicio de servicios. "Reporte enviado a <organismo>" se deja como está
  (va con el ruteo por organismo, aplazado).
  Respaldos: `app.js.bak-20261205-t6`, `sw.js.bak-20261205-t6`. Revertir: copiarlos sobre los originales.
- **Contraseña WPA2 comentada en `hostapd.conf`:** eliminada (archivo modificado a las 15:45). El respaldo
  `hostapd.conf.bak-wpa2` se conserva para poder volver a WPA2, con permisos `600` (solo root).
  **Si se vuelve a WPA2, hay que poner una contraseña nueva:** la vieja ya aparece en el manual original.
- **Contador de clientes (aplicado):** `/opt/gt/app/main.py`, `ap_clients()` usa `/usr/sbin/iw dev wlan0`
  (configurable con `GT_IW_BIN` / `GT_AP_IFACE`) en lugar de `iw dev SoftAp0`. Prueba (17:45): sin clientes →
  `"clients": 0`; con el iPhone conectado → `"clients": 1` en `/api/health` (antes siempre `None`).
  Respaldo: `main.py.bak-20261205-t6` (versión de la tarea 4). Revertir: copiarlo sobre `main.py` y
  `sudo systemctl restart gt-backend`.
- **Perfil `Redmi13` (aplicado):** `/opt/gt/tools/gt-ap-mode.sh client` levanta `netplan-wlan0-Redmi13`
  (configurable con `GT_CLIENT_CONN`) en lugar de `Redmi13`, que no existía. Se conserva el cambio de la tarea 5.
  No se probó en vivo (pasar a modo cliente apaga el AP). Nota: también existe el perfil `ISIA-Lab` con conexión
  automática; en modo cliente NetworkManager puede preferirlo si ambos están al alcance.
  Respaldo: `gt-ap-mode.sh.bak-20261205-t6` (versión de la tarea 5). Revertir: copiarlo sobre el original.
- **Retención y disco (solo propuesta, no se borró nada):** situación al cierre: 20 reportes, 21,5 GB libres de
  28,7 GB; journal 88 MB, ya limitado a 200 MB (`/etc/systemd/journald.conf.d/50-gt-persist.conf`).
  Cada reporte ocupa menos de 1 KB y ahora hay límite por cliente, así que llenar el disco con reportes no es un
  riesgo realista. Propuesta: (1) alerta en `/api/health` y en el panel si el disco libre baja de 1 GB y rechazo de
  reportes nuevos por debajo de 200 MB; (2) archivar (no borrar) los reportes `synced` de más de 90 días a un CSV
  en `/opt/gt/data/archivo/`; (3) que `gt-mesh` registre solo los cambios de estado mientras el radio se une
  (hoy escribe una línea cada ~5 s), para reducir escrituras en la SD.
- **Reloj (solo propuesta, no se cambió nada):** la Pi no tiene RTC (`/sys/class/rtc` vacío). `systemd-timesyncd`
  está activo pero sin sincronizar desde el reinicio de las 16:35 (no hay Internet en modo AP); al arrancar retoma
  la última hora guardada, por eso tras un apagado largo queda atrasada. Afecta la hora de los reportes y el
  vencimiento de sesiones de 12 h. Propuesta: (1) configurar `timesyncd` (ya instalado, no hace falta `apt`) con
  el PC del centro como servidor NTP por la malla (`NTP=fd12:3456::b635:22ff:fe98:2361`); requiere que el PC del
  centro sirva NTP. (2) Para campo sin malla: módulo RTC I²C (p. ej. DS3231) con batería.

### Tarea T7 — Código "Seguridad / Policía" — cerrada
Plan: `tarea-pi-T7-2026-12-05.md`. El centro agregó el código **T7** ("Seguridad / Policía", prioridad 2).
- **Paso 1 — prueba manual (17:56):** con `gt-mesh` detenido, `socket_write` de
  `LANUBIA|901|T7|C0|Prueba|Claude_Pi||Prueba_T7` → `socket_read`: **`OK|LANUBIA|901|CR-0021`**. El centro lo
  registró como "Seguridad / Policía" (prioridad 2) a las 17:56:58, al primer envío. Solo comandos de socket;
  sin `set`, `save` ni `reset`. `gt-mesh` volvió a arrancar a las 17:56:50.
- **Paso 2 — tabla confirmada por el usuario:** Policía (5 situaciones y valor por defecto) → **T7**;
  Inundación → **T2**; situación desconocida → T6 (sin cambio). El resto, igual.
- **Paso 3 — cambio (aplicado 18:04):**
  - `/opt/gt/app/situaciones.py` (nuevo): tabla de organismos y situaciones con su `Tn`, fuente única para
    `main.py` y `mesh.py` (antes estaba solo en `main.py`).
  - `/opt/gt/app/main.py`: importa la tabla; tipo nuevo `P` ("seguridad") ↔ T7.
  - `/opt/gt/app/mesh.py`: `P` → **T7**; el nombre de la situación va al inicio del detalle
    (`Robo_en_curso:_<descripción>`). Si no cabe en 180 bytes se recorta la descripción, nunca el nombre.
    Los reportes ya enviados conservan su `payload` guardado: no se regeneran.
  - Se modificó también `main.py` (no solo `mesh.py` como decía el plan) porque el `Tn` se decide al crear el
    reporte y se guarda como letra de tipo; sin el tipo `P`, Policía habría seguido saliendo como T6.
  - Pruebas previas (base temporal): Policía → T7 con prefijo; Inundación → T2; texto largo → 179 bytes con el
    nombre intacto; reporte sin organismo → T6; payload ya guardado → se reenvía idéntico; `/api/orgs` sin cambios.
  - **Respaldos:** `main.py.bak-20261205-t7`, `mesh.py.bak-20261205-t7`.
  - **Revertir:** copiar los dos `.bak-20261205-t7` sobre los originales y
    `sudo systemctl restart gt-backend gt-mesh` (`situaciones.py` puede quedar: las versiones viejas no lo usan).
- **Paso 4 — prueba de extremo a extremo (18:06):** iPhone `192.168.50.95`, Policía / "Robo en curso",
  descripción "Prueba T7" → `NUBIA-000021`, tipo `P`, enviado al primer intento (59 bytes) y confirmado como
  **CR-0022**. En el panel del centro aparece como **"Seguridad / Policía"** con el detalle `Robo_en_curso:…`.

## Decisiones aplazadas

- **Ruteo por organismo.** Idea: un router de borde por centro (Bomberos, Policía, …) y que el organismo elegido en
  el portal decida el destino. Requiere: (1) centros interconectados por IP, porque la Pi se une a una sola PAN y
  todo sale por ese router de borde; (2) tabla organismo → IPv6 en `mesh.py`, con destino por defecto para los
  organismos sin router de borde; (3) acuerdo de cambio de contrato con el centro. Se deja para más adelante.
  T7 resuelve cómo **ve** el centro los reportes de Policía, pero no a **dónde** van: sigue habiendo un único destino.
- **Título del portal tras enviar.** Mientras no haya receptor por organismo, conviene no decir
  "Reporte enviado a Policía Nacional". Sigue pendiente después de T7.

## Observaciones

- El formulario del portal no tiene campo de prioridad: los reportes del portal salen con prioridad `media`.
- WhatsApp envía `POST /chat` a la Pi (respuesta 405) porque el DNS cautivo resuelve todo a `192.168.50.1`. Sin impacto.
- `gt-mesh` reabre el socket UDP cada 25 vueltas (~2,5 min) por diseño. Tras unirse a la red, el primer socket se
  cierra antes (~30 s) porque el contador de vueltas también avanza mientras el radio se une. Sin impacto.
- `iw`, `hostapd_cli`, `nft` y `sqlite3` están instalados en `/usr/sbin` o `/usr/bin`, fuera del `PATH` de `wilink`.
- `wilink` no está en el grupo `gt`: `/opt/gt/data` solo se lee con `sudo -u gt`.

## Archivos de trabajo en `~` (se pueden borrar)

`~/tarea3/`, `~/tarea4/`, `~/tarea5/`, `~/tarea6/` y `~/t7/` (copias preparadas, scripts `aplicar*.sh` y la prueba manual de T7),
`~/tarea1-20261205.txt` (salida de la tarea 1). **No borrar** `~/claves-wilink.txt`.
