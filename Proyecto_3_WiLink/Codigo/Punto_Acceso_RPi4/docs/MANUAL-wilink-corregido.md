# Manual de la Raspberry Pi `WiLink` — Punto de Encuentro Wi-SUN

Documento técnico del equipo que funciona como **punto de acceso ciudadano** y
**nodo de la malla Wi-SUN** del piloto *Red Urbana Resiliente* (La Nubia,
Manizales).

Todo lo que sigue está verificado en el equipo el **2026-12-04**.

> **Versión corregida (2026-12-05)**, revisada contra el centro de recepción WILINK v2.
> Cambios frente a `MANUAL-wilink.md`: respuestas del centro (§7), reintentos (§8),
> código `T5` (§6 y §16), métricas (§14), aviso sobre `wisun reset` (§13) y
> **se quitaron las contraseñas** (§3.2 y §10).
>
> **Actualizado con las tareas de campo del 2026-12-05** ([resumen de campo](../RESUMEN-campo-20261205.md),
> [estado de la Pi](estado-gt-wilink-2026-12-05.md)): servicios y arranque (§5.1 y §11), código `T7`
> para Policía (§6), texto del portal (§7), rutas públicas de la API (§9) y pendientes resueltos (§16).
> El resto describe el equipo como estaba el 2026-12-04; el estado de esa fecha (§14) se deja como registro.

---

## 1. Qué hace este equipo

Un ciudadano se conecta al Wi-Fi, llena un formulario y su reporte sale por radio
hasta el centro de recepción. El sistema está diseñado para funcionar **sin
Internet** y **sin perder reportes**.

```
Celular ─WiFi─► wlan0 (AP) ─► nginx :80 ─► portal (HTML/JS)
                                  │
                                  └─ /api/ ─► FastAPI :8000 ─► SQLite
                                                                 ▲
                                                     gt-mesh ────┘
                                                         │ UART /dev/ttyAMA3
                                                         ▼
                                                 Radio WS8858 ══ malla ══► Centro
```

Este equipo **no es border router**: corre firmware *SoC Socket* en el radio y no
tiene `wsbrd` ni `cpcd`. El border router es el extremo opuesto de la malla.

---

## 2. Hardware y sistema

| Elemento | Valor |
|---|---|
| Placa | Raspberry Pi 4 Model B Rev 1.2 |
| Hostname | `WiLink` |
| Sistema | Debian GNU/Linux 13 (trixie), aarch64 |
| Kernel | `6.18.65+rpt-rpi-v8` |
| RAM | 2 GB |
| Almacenamiento | 29 GB microSD (≈22 GB libres) |
| Alimentación | `throttled=0x0` (sin caídas de tensión) |

---

## 3. Red

### 3.1 Ethernet — gestión

| Parámetro | Valor |
|---|---|
| Interfaz | `eth0` |
| Dirección | **192.168.3.50/24** (estática) |
| Perfil NetworkManager | `netplan-eth0` |
| Puerta de enlace | ninguna (`never-default`) |

Se usa para administración. **No** es la salida a Internet del equipo.

### 3.2 Wi-Fi — punto de acceso

| Parámetro | Valor |
|---|---|
| Interfaz | `wlan0` |
| SSID | **RED-EMERGENCIA-GT01** |
| Modo | AP (`hostapd`, driver `nl80211`) |
| Banda | 2.4 GHz, canal 6, 20 MHz |
| Dirección | **192.168.50.1/24** |
| Clientes máximos | 64 |
| DHCP | `192.168.50.50` – `192.168.50.200`, 12 h |
| DNS | `192.168.50.1` |

> **El AP está abierto, sin contraseña.** Se cambió así el 2026-12-04 a las
> 14:56 para que el ciudadano no tenga que escribir nada en una emergencia. La
> configuración WPA2 anterior quedó guardada en
> `/etc/hostapd/hostapd.conf.bak-wpa2` (SSID `RED-EMERGENCIA-GT01`; la clave
> está en ese archivo y no se copia en este manual).
>
> Para volver a WPA2:
>
> ```bash
> sudo cp /etc/hostapd/hostapd.conf.bak-wpa2 /etc/hostapd/hostapd.conf
> sudo systemctl restart hostapd
> ```

### 3.3 Portal cautivo

`dnsmasq` resuelve **cualquier** dominio a `192.168.50.1` (`address=/#/192.168.50.1`)
y anuncia el portal por DHCP (opción 114). nginx redirige las sondas de detección
de Android, Apple y Windows:

```
/generate_204, /gen_204, /hotspot-detect.html, /connecttest.txt, /ncsi.txt → 302 a http://192.168.50.1/
```

Estado actual: hay **7 dispositivos** con concesión DHCP activa.

---

## 4. Radio Wi-SUN

### 4.1 Módulo

| Elemento | Valor |
|---|---|
| Módulo | Silent Smart **WS8858** |
| SoC | `EFR32FG25A221F1920IM56` |
| Firmware | Wi-SUN Sockets Application (SoC Socket) |
| Rol en la malla | **FFN** (router de pleno derecho) |
| MAC | `4c:97:a1:ff:fe:68:d0:de` |
| IPv6 global | **`fd12:3456::4e97:a1ff:fe68:d0de`** |
| IPv6 link-local | `fe80::4e97:a1ff:fe68:d0de` |
| Border router | **`fd12:3456::b635:22ff:fe98:2361`** |
| Padre RPL | el mismo border router (1 salto) |
| Potencia TX | 20 dBm |
| Estado | **`Operational (5)`** |

### 4.2 Cableado

| WS8858 | Función | Pin físico de la Pi | GPIO |
|---|---|---|---|
| `PA8` | TX del radio | **29** | GPIO5 = RXD3 |
| `PA9` | RX del radio | **7** | GPIO4 = TXD3 |
| `GND` | masa | **6** | — |
| `3V6` | alimentación | **1** (3.3 V) | — |
| `IOVDD` | anillo de E/S | **17** (3.3 V) | — |
| `PA00` | RTS | 31 | GPIO6 = CTS3 |
| `PA10` | CTS | 26 → GND | GPIO7 = RTS3 |

Reglas que no se pueden violar:

1. **Una sola masa**: solo `GND` al pin 6. `PA9` a GND mata la recepción.
2. **`IOVDD` (pin 17) es obligatorio**: sin él los pines del chip no existen.
3. **`NRST` flotante**: a GND el chip queda en reset permanente.
4. **`PA8`/`PA9` cruzados**.
5. **Nunca 5 V**.

### 4.3 UART

```
/boot/firmware/config.txt
  enable_uart=1
  dtoverlay=disable-bt
  dtoverlay=uart3
```

Dispositivo: **`/dev/ttyAMA3`**, 115200 8N1, sin control de flujo.
Verificación:

```bash
pinctrl get 4     # GPIO4 = TXD3
pinctrl get 5     # GPIO5 = RXD3
```

El puerto es **exclusivo**: solo un proceso puede usarlo. Por eso `gt-mesh` lo
toma y los scripts de diagnóstico lo sueltan primero.

---

## 5. Software

### 5.1 Servicios

| Unidad | Función | Estado |
|---|---|---|
| `hostapd` | Red Wi-Fi del AP | activo · disabled (lo levanta `gt-ap-boot`) |
| `gt-netup` | IP del AP + arranca DHCP | activo |
| `gt-dnsmasq` | DHCP, DNS y portal cautivo | activo |
| `gt-firewall` | nftables: aísla al ciudadano | activo · enabled (carga **antes** que `hostapd`) |
| `gt-backend` | API FastAPI + SQLite | activo · enabled |
| `gt-mesh` | **Puente UART con el radio** | activo · enabled |
| `nginx` | Portal y proxy `/api/` | activo · enabled |
| `gt-ap-boot` | Enciende el AP en cada arranque | activo · enabled |
| `gt-sync.timer` | Store-and-forward HTTP (alternativa) | inactivo |

`gt-netup` y `gt-dnsmasq` llevan `ExecCondition`: si `hostapd` no está activo, no arrancan.
`gt-firewall` lleva `Before=hostapd.service gt-netup.service gt-dnsmasq.service gt-ap-boot.service`.

### 5.2 Puertos

| Puerto | Proceso | Alcance |
|---|---|---|
| 80/tcp | nginx | todas las interfaces |
| 443 | — | no se usa |
| 8000/tcp | FastAPI | **solo 127.0.0.1** |
| 22/tcp | sshd | todas |
| 67/udp | dnsmasq | DHCP |
| 53 | dnsmasq | `192.168.50.1` |

Nadie de la red del AP llega a `:8000`: solo nginx, por loopback.

### 5.3 Rutas

```
/opt/gt/app/main.py          API (FastAPI)
/opt/gt/app/mesh.py          puente UART
/opt/gt/app/sync.py          alternativa HTTP
/opt/gt/tools/mesh_sim.py    simulador del firmware
/opt/gt/tools/mesh-selftest.sh  autotest
/opt/gt/tools/gt-ap-mode.sh  conmuta AP ↔ cliente
/opt/gt/venv                 Python aislado
/opt/gt/data/gt.db           base de datos
/opt/gt/data/mesh-status.json  estado del enlace
/opt/gt/data/mesh-sockets.json registro de sockets
/usr/local/bin/wisun-cli     atajo de consola del radio
/usr/local/sbin/gt-netup.sh  IP del AP
/var/www/gt                  portal (HTML/CSS/JS)
/etc/gt/gt.env               parámetros
/etc/gt/firewall.nft         reglas nftables
/etc/hostapd/hostapd.conf    SSID y seguridad
/etc/dnsmasq.d/gt.conf       DHCP/DNS
/etc/nginx/sites-available/gt-portal
```

---

## 6. Cómo se envían los datos

### Paso 1 — El ciudadano reporta

`POST /api/reports` con:

```json
{"org":"bomberos","situacion":"fuga_gas","sector":"Bloque H",
 "reporter_name":"Ana Torres","descripcion":"Olor fuerte a gas"}
```

El backend valida:

- `org` pertenece a `bomberos | salud | policia`;
- `situacion` existe **para ese organismo**;
- `reporter_name` tiene al menos 2 caracteres;
- `descripcion`, al menos 5.

### Paso 2 — Se guarda en SQLite

Se asigna el id (`NUBIA-000123`) desde la tabla `counters` y se inserta con
`sync_state = 'pending'`. **Se responde al ciudadano en ese momento**, sin
esperar al radio.

### Paso 3 — `gt-mesh` lo toma

Cada 5 segundos:

1. Abre la consola (`/dev/ttyAMA3`) si hace falta.
2. Consulta `wisun get wisun` y exige `Operational`.
3. Abre o reutiliza un socket UDP.
4. Toma el siguiente reporte vencido de la cola.
5. Arma el mensaje y lo escribe.

### Paso 4 — El mensaje

```
wisun socket_write <socket> fd12:3456::b635:22ff:fe98:2361 1234 <payload>
```

Formato real (contrato del centro, **≤ 180 bytes**):

```
PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle
LANUBIA|11|T3|C0|Bloque_H|Ana_Torres||Olor_fuerte_a_gas_en_el_pasillo
```

| Campo | Origen |
|---|---|
| `punto` | `GT_POINT_NAME` en mayúsculas |
| `turno` | número del id (`NUBIA-000123` → `123`) |
| `Tn` | tipo de novedad según la situación |
| `Cn` | cantidad de personas (hoy siempre `C0`) |
| `sector` | lugar elegido |
| `nombre` | nombre del reportante |
| `referencia` | vacío |
| `detalle` | descripción |

Códigos `Tn`:

| Código | Significado | Organismo |
|---|---|---|
| `T1` | salud | CRUE |
| `T2` | rescate | Bomberos |
| `T3` | incendio / fuga de gas | Bomberos |
| `T4` | infraestructura | Bomberos |
| `T6` | otro | Sin organismo o situación desconocida |
| `T7` | seguridad | Policía (desde 2026-12-05) |

El código sale del organismo y la situación elegidos (tabla en `situaciones.py`): Salud → `T1`;
Bomberos → `T3` (incendios, gas, materiales peligrosos), `T2` (rescates, inundación) o `T4` (árbol caído,
riesgo eléctrico); Policía → `T7`. El nombre de la situación va al inicio del detalle (`Robo_en_curso:_…`)
y nunca se recorta.

`T5` **no se usa** desde la Pi: en el centro significa *Persona extraviada /
búsqueda* (prioridad 1). No usarlo para otra cosa (ver §16).

Los espacios se reemplazan por `_`; los acentos se eliminan (`NFKD` → ASCII);
se recortan `|`, `;` y comillas. Si el texto excede 180 bytes se recorta primero
`detalle`, luego `nombre` y `sector`. (El contrato del centro dice `detalle` y
luego `referencia`; como la Pi manda `referencia` vacía, el resultado es el mismo.)

### Paso 5 — Se marca como enviado

`sync_state = 'sent'` y se guarda el payload exacto en `reports.payload` para
poder reenviarlo idéntico.

---

## 7. Cómo se reciben las respuestas

El centro responde **por el mismo socket**. `gt-mesh` lee con
`wisun socket_read <socket>` y parsea líneas con este formato:

```
OK|LANUBIA|11|CR-0011        → el centro lo recibió y lo guardó
ERR|LANUBIA|11|<motivo>      → el centro lo recibió, pero el formato está mal
```

- El punto siempre viene en **MAYÚSCULAS** (`LANUBIA`).
- El centro solo responde `ERR` cuando el mensaje tiene forma de reporte pero
  algún campo está mal; el motivo dice cuál (puede traer tildes en UTF-8).
- Si llega otra vez el mismo turno con el mismo texto, el centro no duplica y
  devuelve el mismo `CR-`.

- El **turno** identifica el reporte (`report_for_turno`): el centro no repite el
  id completo.
- `OK` → `sync_state = 'synced'`, se guardan `remote_id` y `confirmed_at`.
- `ERR` → `sync_state = 'rejected'` con el motivo; **no se reintenta**.
- Cualquier otra cosa se ignora.

El portal consulta `GET /api/reports/{id}` cada 2 segundos y muestra
**"Recibido por el centro."** cuando el estado llega a `synced` (texto cambiado en la tarea 6).

> **Ojo:** el `OK` solo significa que **el centro lo recibió y lo guardó**. No
> significa que alguien lo vio ni que el organismo lo atendió: cuando el
> operador marca "Visto" en el panel del centro, eso **no** se le avisa a la
> Pi. El texto correcto sería **"Recibido por el centro"** (pendiente, §16).

> El eco del propio nodo **no** cuenta como confirmación: se exige la marca
> `OK` y el turno.

---

## 8. Estados y reintentos

| `sync_state` | Significado |
|---|---|
| `pending` | En cola, nunca se envió |
| `sent` | Escrito al radio, esperando confirmación |
| `synced` | El centro confirmó |
| `rejected` | El centro lo rechazó; no se reintenta |
| `failed` | Fallo de envío; reintento programado |

- Un solo reporte en vuelo a la vez; se esperan **40 s** la respuesta
  (`GT_MESH_ACK_WAIT=40` en `/etc/gt/gt.env`).
- Sin respuesta, se reintenta a **1 min y luego cada 2 min**, **para siempre**.
  Se alternan reportes nuevos y reintentos. Con un OK del centro o cuando el
  radio vuelve a Operational, lo que esperaba sale de inmediato.
- **Vigilante:** si el radio pasa 8 min fuera de Operational (20 min buscando
  red o autenticándose) o 8 min enviando sin ningún OK, la Pi lo saca de la red
  y lo vuelve a unir (`wisun disconnect` + `wisun join_fan11`), sin reiniciar
  nada. `/api/health` lo muestra en `rejoins` y `last_rejoin_reason`.
- `GT_MESH_MAX_ATTEMPTS` (12) **solo cambia la etiqueta** del reporte
  ("sin confirmación tras muchos intentos"); **no** detiene el envío.
- Cada reintento manda el **mismo texto** guardado en `reports.payload`, así el
  centro no duplica.
- **Ningún reporte se descarta.** Solo `rejected` (respuesta `ERR`) deja de
  reintentarse.

---

## 9. API

| Método | Ruta | Quién | Qué hace |
|---|---|---|---|
| GET | `/api/health` | público | Estado del gateway y de la malla |
| GET | `/api/orgs` | público | Catálogo de organismos y situaciones |
| POST | `/api/reports` | público | Crea un reporte |
| GET | `/api/reports/{id}` | público | Estado de entrega de un reporte. **Hoy también devuelve sector, descripción y situación** (defecto 37) |
| GET | `/api/reports/public` | público | Hasta 100 reportes abiertos con sector y descripción. El portal no la usa (defecto 37) |
| GET | `/api/reports` | organismo/admin | Lista filtrada por organismo |
| PATCH | `/api/reports/{id}` | organismo/admin | Cambia estado (solo los suyos) |
| GET | `/api/mesh` | organismo/admin | Detalle del enlace |
| POST | `/api/auth/login` | público | Token Bearer |
| POST | `/api/auth/logout` | autenticado | Cierra sesión |
| GET | `/api/me` | autenticado | Usuario y organismo |
| GET/POST/PATCH | `/api/users` | admin | Gestión de usuarios |
| GET | `/api/stats` | organismo/admin | Totales. **Hoy muestra a cada organismo los de todos** (defecto 37) |

**Aislamiento:** un usuario `responder` solo ve y modifica reportes cuyo `org`
coincide con el suyo. El `admin` ve todo.

---

## 10. Portal

- **HTML + CSS + JavaScript puro**, sin framework ni build.
- Servido por nginx desde `/var/www/gt`.
- Dos pestañas: **Reportar** y **Organismos**. No hay listado público.

Formulario en cascada:

1. **Organismo** (desplegable).
2. **Situación** (desplegable que se llena según el organismo).
3. **Sector** (desplegable + "Otro lugar…").
4. **Nombre** (obligatorio) y **descripción**.

### Credenciales

| Organismo | Usuario |
|---|---|
| Bomberos y Gestión del Riesgo | `bomberos` |
| CRUE — Salud | `salud` |
| Policía Nacional | `policia` |
| Administrador | `admin` |

> Las contraseñas **no se escriben en este manual**. Como el Wi-Fi del AP está
> abierto, quien las conozca puede entrar al panel y cambiar reportes:
> cámbialas en la Pi y guárdalas aparte (ver §16).

---

## 11. Cómo se levanta la interfaz

### Arranque normal (automático)

`gt-ap-boot.service` corre 3 segundos después del arranque y ejecuta
`gt-ap-mode.sh ap`, que:

1. marca `wlan0` como no administrada por NetworkManager;
2. desconecta y limpia direcciones viejas;
3. desactiva el ahorro de energía del chip;
4. carga el firewall (`gt-firewall`); **si falla, el AP no se levanta**;
5. arranca `hostapd`;
6. arranca `gt-netup` (IP + DHCP).

### Manual

```bash
sudo /opt/gt/tools/gt-ap-mode.sh status   # ver estado
sudo /opt/gt/tools/gt-ap-mode.sh ap       # encender AP
sudo /opt/gt/tools/gt-ap-mode.sh client   # volver a modo cliente Wi-Fi
```

`ap` se niega a ejecutarse si `eth0` no tiene IP: encenderlo sin otra vía de
gestión deja el equipo inaccesible.

---

## 12. Operación diaria

```bash
sudo systemctl status gt-mesh gt-backend nginx hostapd
sudo journalctl -u gt-mesh -f          # envíos y confirmaciones
sudo journalctl -u gt-backend -f

cat /opt/gt/data/mesh-status.json | python3 -m json.tool
curl -s http://192.168.50.1/api/health | python3 -m json.tool

sudo sqlite3 /opt/gt/data/gt.db \
  "SELECT sync_state, COUNT(*) FROM reports GROUP BY sync_state;"
```

### Hablar con el radio

```bash
sudo wisun-cli "wisun get wisun"
sudo wisun-cli "wisun ping fd12:3456::b635:22ff:fe98:2361"
sudo wisun-cli "wisun udp_client" "wisun socket_close N"
```

O consola interactiva:

```bash
sudo systemctl stop gt-mesh
picocom -b 115200 /dev/ttyAMA3     # salir: Ctrl+A, Ctrl+X
sudo systemctl start gt-mesh
```

---

## 13. Diagnóstico rápido

| Síntoma | Causa | Solución |
|---|---|---|
| No aparece el SSID | `hostapd` caído o `wlan0` en modo cliente | `gt-ap-mode.sh ap` |
| Conecta pero no hay portal | `dnsmasq` o nginx caídos | `systemctl restart gt-dnsmasq nginx` |
| `link: joining` | El nodo no encontró la red | Verificar el border router encendido |
| `link: degraded` + `no se pudo abrir el socket` | Tabla de sockets del firmware llena | `wisun socket_close` de los huérfanos o reiniciar el módulo (**nunca** `wisun reset`: borra la configuración) |
| Reportes en `failed` | Fallo de envío | Revisar `last_sync_error` y el journal |
| `delivered: 0` con `sent` creciendo | El centro no confirma | Falta el receptor en el centro |
| El radio no responde | Alimentación o cableado | `pinctrl set 5 pd` → si da `lo`, la línea flota |

---

## 14. Estado actual (2026-12-04)

| Métrica | Valor |
|---|---|
| Reportes en base | 13 |
| Confirmados por el centro | **13** (`synced`) |
| Enviados por el puente | 5 (*) |
| Entregados | 5 (*) |
| Fallidos | 0 |
| Rechazados | 0 |
| Clientes DHCP activos | 7 |

(*) No cuadra con los 13 confirmados; probablemente se cuenta desde el último
arranque de `gt-mesh`. Verificar en la Pi.

Comprobado en el centro el 2026-12-05: tiene los 13 reportes de `LANUBIA`
(turnos 1 a 13 → `CR-0001` a `CR-0013`), sin duplicados.

---

## 15. Backups

Antes de cada instalación se guarda:

```
/root/gt-backup-<fecha>/config.tgz
```

Y junto a cada archivo modificado queda un `.bak-<fecha>`.

Restauración:

```bash
sudo systemctl disable --now gt-mesh gt-backend gt-dnsmasq gt-netup gt-firewall gt-ap-boot
sudo tar xzf /root/gt-backup-<fecha>/config.tgz -C /
sudo systemctl daemon-reload
sudo systemctl restart nginx
```

---

## 16. Limitaciones y pendientes

1. **El AP está abierto.** Es una decisión de usabilidad; si se quiere WPA2,
   restaurar `hostapd.conf.bak-wpa2`.
2. ~~No hay código de seguridad en el contrato.~~ **Resuelto el 2026-12-05:** Policía
   viaja como `T7` («Seguridad / Policía»), acordado con el centro. **No usar `T5`**:
   en el centro es *Persona extraviada / búsqueda*.
3. **Un solo radio.** No puede ser AP y cliente a la vez en canales distintos: el
   chip exige `#channels <= 1`.
4. **La malla no existe en Linux.** No hay `tun0` ni ruta a `fd12:3456::/64`; el
   único que alcanza la malla es el firmware, y se usa `wisun ping`.
5. **`gt-sync` no se usa.** `GT_UPLINK=mesh` hace que salga de inmediato.
6. ~~Texto del portal.~~ **Resuelto el 2026-12-05 (tarea 6):** dice "Recibido por el centro." (§7).
7. **Contraseñas.** Cambiadas el 2026-12-05 con `cambiar_claves.py` (tarea 4), con límite de
   intentos y sesiones de 12 h. `main.py` conserva contraseñas por defecto para crear los usuarios
   en una instalación nueva: cambiarlas enseguida.
8. **Privacidad de la API (defecto 37, abierto).** Sin iniciar sesión se puede leer el sector y la
   descripción de los reportes (§9). Plan en `tarea-pi-privacidad-panel-2026-12-05.md`.
