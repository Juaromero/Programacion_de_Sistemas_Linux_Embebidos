# Documento 2 — Matriz de verificación y plan de pruebas

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026
Integrantes y roles: ver [Documento 4](04_Declaracion_participacion.md). Cómo ejecutar cada prueba: [guía de ejecución](Guia_ejecucion_pruebas.md).

**Contenido:** [1. Estrategia](#1-estrategia-de-verificación) · [2. Matriz](#2-matriz-de-verificación) · [3. Casos unitarios](#3-casos-de-prueba-unitarios) · [4. Casos de integración](#4-casos-de-prueba-de-integración) · [5. Registro de resultados](#5-registro-de-resultados) · [6. Defectos encontrados](#6-defectos-encontrados-y-corregidos)

---

## 1. Estrategia de verificación

La matriz verifica la **arquitectura V2**: kit FG25-PK6011A como Border Router RCP + PC con Linux en el centro, y Raspberry Pi 4 + WS8858FLS en el punto ([Documento 1, sección 2.1](01_Especificacion_tecnica_y_arquitectura.md#21-evolución-de-la-arquitectura)). Las pruebas que ya se aprobaron en V1 (Raspberry Pi 5 + HAT) se **repiten en V2**. Sus resultados de V1 se conservan en la sección 5 como antecedente.

Las pruebas se ejecutan por capas, sin pasar a la capa siguiente hasta aprobar la anterior:

1. **Radios aislados:** programación y verificación del firmware, identificación (ID), consola del SoC Socket.
2. **Enlace host ↔ microcontrolador:** USB/UART + CPC en el centro; consola UART en la Raspberry Pi 4 del punto.
3. **Red Wi-SUN:** Border Router listo, unión de nodos, ping, UDP en los dos sentidos, multisalto y recuperación.
4. **Software del centro:** formatos, duplicados, prioridades, base de datos y API, con el simulador `probar.py` y sin radios.
5. **Integración de extremo a extremo:** portal del punto → malla → centro → confirmación → panel.
6. **Producto:** bring-up, factory reset, arranque autónomo, instrumentación soft y uso por personas no expertas.

### 1.1 Herramientas de inspección

| Herramienta | Para qué se usa |
|---|---|
| **Simplicity Commander** (`device info`, `flash`, `verify`) | Identificar radios y grabar y verificar el firmware |
| Registro de **cpcd** y **wsbrd** (`trace = 15.4,icmp,dhcp,rpl,mpl,drop`) | Enlace con el RCP, unión de nodos, rutas RPL y tramas recibidas |
| D-Bus de wsbrd | Lista de nodos y padres RPL (lo usan `wisun_nodos.py` y `red.py`) |
| `ping` (desde el PC del centro) y `wisun ping` (desde el radio) | Alcanzabilidad y latencia |
| `journalctl -k` | Desconexiones del USB del kit |
| `probar.py` | Simulador de punto de acceso: 11 mensajes de prueba |
| `medir_alcance.py` | Mediciones de alcance |
| `curl` y el navegador | API y panel |
| `unittest` | *Pendiente:* pruebas unitarias automáticas del software del centro |
| `top`, `/proc`, `ss`, `ip -s link`, `strace`, `valgrind`, `systemtap` | *Pendiente:* instrumentación soft (memoria, CPU, canal de red, puertos, periféricos) |

### 1.2 Registro

Cada prueba guarda su evidencia en [`Resultados_Pruebas/`](Resultados_Pruebas/) con su identificador, y se actualiza la columna *Estado* de la matriz.

---

## 2. Matriz de verificación

**Implementa** = persona que desarrolló la función. **Prueba** = persona que la verificó, distinta de quien la implementó. *Pendiente de completar con el equipo.*

| ID | Requerimiento | Prueba | Herramienta | Implementa | Prueba | Estado V2 | Evidencia |
|---|---|---|---|---|---|---|---|
| UT-RF-01 | — | Grabar y verificar `wisun_rcp_centro.s37` en el kit (ID …2361) | Commander | | | ⏳ Por documentar | |
| UT-RF-02 | — | Grabar y verificar `nodo_soc_socket_uart.s37` en los WS8858FLS (d0de, d0df) | Commander | | | ⏳ Por documentar | |
| UT-RF-03 | RF-03 | Consola del SoC Socket: `wisun get wisun` → `Operational (5)` | Consola UART | | | ⏳ Por repetir (✅ en V1) | |
| UT-SBC-01 | RF-02 | El PC ve el kit por una ruta fija (`/dev/serial/by-id/…`) | `ls`, `journalctl -k` | | | ⏳ Por documentar | |
| UT-SBC-02 | RF-02 | `cpcd` conecta con el RCP a 921600 con RTS/CTS | Registro de cpcd | | | ✅ Funcionando (4-dic) | *pendiente* |
| UT-SBC-03 | RF-02 | Vinculación ECDH (`--bind ecdh` → `Binding successful`) | cpcd | | | ✅ Hecha (V2) | *pendiente* |
| UT-SBC-04 | RF-01 | `wsbrd` arranca: `Wi-SUN Border Router is ready` y `tun0` con `fd12:3456::b635:22ff:fe98:2361` | Registro de wsbrd, `ip addr` | | | ✅ Funcionando (4-dic) | *pendiente* |
| UT-SBC-05 | RF-03 | La Raspberry Pi 4 envía y recibe por UART3 con su radio | Consola, programa del punto | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-01 | RF-05 | Formatos completo, corto y libre; códigos T/C/S | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-02 | RF-07 | Duplicado = mismo punto + turno + contenido; turno repetido con otro contenido = reporte nuevo con aviso | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-03 | RF-07 | Aviso de turnos faltantes (7 → 9 avisa "falta el 8") | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-04 | RF-05 | Prioridad: C3/C4 suben un nivel | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-05 | RNF-04 | El panel escapa el HTML recibido | Navegador | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-06 | — | Un solo receptor en el UDP 1234 (mensaje claro si el puerto está ocupado) | Terminal | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-07 | RF-05..08 | Pruebas unitarias automáticas de `formato.py` y `almacen.py` | `unittest` | | | ⏳ Pendiente | |
| IT-01 | RF-01 | Unión de un nodo: EAPOL → DHCPv6 → RPL DAO | Registro de wsbrd, `wisun_nodos.py` | | | ⏳ Por documentar | |
| IT-02 | RF-01 | Ping del centro a cada radio | `ping` | | | ✅ d0df: 323–365 ms, 0 % (4-dic) | *pendiente* |
| IT-03 | RF-04 | UDP centro → nodo: eco en el puerto 1234 | `nc`, consola del nodo | | | ⏳ Por repetir (✅ en V1) | |
| IT-04 | RF-04, RF-05 | UDP nodo → centro: reporte real con radicado | Consola de `centro.py` | | | ⏳ Por repetir (✅ en V1) | |
| IT-05 | RF-04, RNF-05 | Multisalto: punto → repetidor → centro (2 saltos) y recuperación al apagar el repetidor | `wisun_nodos.py`, `ping` | | | ⏳ Por repetir (✅ en V1) | |
| IT-06 | RF-06 | Portal del punto → centro → `OK\|ENEA\|turno\|CR-NNNN` → CONFIRMADO | Portal + panel | | | ⏳ Por repetir (✅ en V1) | |
| IT-07 | RF-08 | Cambios de estado desde el panel (verificar → despachar → en sitio → atendido) | Navegador + `GET /api/historial` | | | ⏳ Por repetir (✅ en V1) | |
| IT-08 | RF-09 | El panel muestra solo los radios en línea (ping cada 60 s) | Panel, pestaña Red | | | ⏳ Por repetir (✅ en V1) | |
| IT-09 | RF-10 | Panel desde otro equipo de la red local del centro, sin internet | Celular o portátil | | | ⏳ Pendiente | |
| IT-10 | RNF-02 | Arranque autónomo con `systemd` (cpcd → wsbrd → centro.py) y reinicio ante fallas | `systemctl`, `journalctl` | | | ⏳ Pendiente | |
| IT-11 | RNF-05 | Desconexión y reconexión del USB del kit: la red vuelve sola | `journalctl`, `wisun_nodos.py` | | | ⏳ Pendiente | |
| BU-01 | RF-11 | **Bring-up:** configuración inicial de un equipo nuevo siguiendo el manual | *Por definir* | | | ⏳ Pendiente | |
| FR-01 | RF-12 | **Factory reset:** el equipo vuelve al estado de bring-up | *Por definir* | | | ⏳ Pendiente | |
| FR-02 | RF-12 | Bring-up de nuevo después del factory reset | *Por definir* | | | ⏳ Pendiente | |
| FR-03 | RF-12 | Protección contra un reset accidental | *Por definir* | | | ⏳ Pendiente | |
| SE-01 | RF-13 | **Sensado / actuación** de la variable física | *Por definir* | | | ⏳ Pendiente | |
| IS-01 | RF-14 | **Instrumentación:** memoria y CPU de cpcd, wsbrd y centro.py | `top`, `/proc` | | | ⏳ Pendiente | |
| IS-02 | RF-14 | **Instrumentación:** uso del canal (bytes de `tun0`, puertos en uso) | `ip -s link`, `ss` | | | ⏳ Pendiente | |
| IS-03 | RF-14 | **Instrumentación:** acceso a periféricos (VCOM del kit, UART3 de la Pi 4) | `strace`, `lsof` / `systemtap` | | | ⏳ Pendiente | |
| IS-04 | RF-14 | Fugas de memoria en `cpcd` | `valgrind` | | | ⏳ Pendiente | |
| RB-01 | RF-06, RF-07 | Corte del centro con 3 reportes en PENDIENTE en el punto: al volver, llegan todos y sin duplicados | Log de `centro.py`, `ver.py` | | | ⏳ Pendiente | |
| RB-02 | RF-03, RF-04 | Reinicio del radio del punto: el punto vuelve a abrir el socket y el siguiente reporte llega | Log del programa del punto | | | ⏳ Pendiente | |
| RB-03 | RF-05 | Reporte con un detalle de 120 caracteres: se corta de forma predecible y el centro no falla | Log de `centro.py`, panel | | | ⏳ Pendiente | |
| RB-04 | RF-05, RNF-04 | Mensajes mal formados (`ENEA\|abc`, vacío, binario): `ERR` o mensajes libres, sin caídas | Log de `centro.py` | | | ⏳ Pendiente | |
| RB-05 | RF-07 | Ráfaga de 20 reportes en 1 minuto: llegan todos, sin avisos falsos de turnos faltantes | Log de `centro.py`, `ver.py` | | | ⏳ Pendiente | |
| RB-06 | RNF-02, RNF-05 | Estabilidad: 1 hora con un reporte por minuto (60 de 60) y memoria estable | Log de `centro.py`, `top`, `/proc` | | | ⏳ Pendiente | |
| ME-01 | — | Señal (RSSI) y pérdida según la distancia, con y sin línea de vista | `medir_alcance.py`, registro de wsbrd | | | ⏳ Pendiente | |
| ME-02 | — | Latencia a 1 y 2 saltos (`ping -c 100`) | `ping` | | | ⏳ Pendiente | |
| ME-03 | RNF-05 | Tiempo de unión de un nodo y de recuperación de RPL (3 repeticiones cada uno) | Cronómetro, registro de wsbrd | | | ⏳ Pendiente | |
| ME-04 | — | Capacidad: mayor tasa de reportes por minuto sin pérdidas (10, 20, 40, 80) | Script de ráfagas, `ver.py` | | | ⏳ Pendiente | |
| ME-05 | RNF-03 | Usabilidad: una persona ajena al proyecto envía un reporte desde su celular sin ayuda | Observación, cronómetro | | | ⏳ Pendiente | |
| CA-01 | RNF-07 | **Carcasa:** los equipos caben y quedan fijos; antena, USB, alimentación y UART accesibles; LEDs o pantalla visibles; ventilación suficiente | Inspección, fotos, `vcgencmd measure_temp` (Pi 4) | | | ⏳ Pendiente | |
| CA-02 | RNF-07 | **Carcasa en operación:** la red funciona igual con los equipos cerrados en la caja (ping y RSSI comparados con la caja abierta) | `ping`, registro de wsbrd | | | ⏳ Pendiente | |

---

## 3. Casos de prueba unitarios

### 3.1 Radios EFR32FG25

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-RF-01/02 | `commander device info` (comprobar los últimos 4 caracteres del ID) → `commander flash` → `commander verify`. Para los módulos, retirar antes la BRD4270B | Verificación exitosa en el radio correcto |
| UT-RF-03 | Abrir la consola a 115200 y ejecutar `wisun get wisun` | `join_state = Operational (5)` |

### 3.2 Enlace host ↔ radio

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-SBC-01 | `ls -l /dev/serial/by-id/` con el kit conectado | Aparece la ruta del J-Link del kit |
| UT-SBC-02 | `sudo cpcd --conf /usr/local/etc/cpcd.conf` | Muestra la versión CPC/APP del secundario, sin errores de E/S |
| UT-SBC-03 | `sudo cpcd --conf … --bind ecdh` | `Binding successful` |
| UT-SBC-04 | `sudo wsbrd -F /etc/wsbrd.conf`, luego `ip -br addr show tun0` | `Wi-SUN Border Router is ready` y `tun0` con la dirección del centro |
| UT-SBC-05 | Consola UART3 de la Pi 4 con el radio del punto | El radio responde a `wisun get wisun` |

### 3.3 Software del centro

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-SW-01..04 | `python3 probar.py` contra `centro.py` en marcha | Cada uno de los 11 mensajes recibe la respuesta esperada (`OK`, `ERR` o ninguna) |
| UT-SW-05 | Enviar un reporte con `<script>` en el detalle | El panel lo muestra como texto |
| UT-SW-06 | Lanzar un segundo `centro.py` | Termina con un mensaje claro de puerto ocupado |

---

## 4. Casos de prueba de integración

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| IT-01 | Encender un nodo con el centro listo | `wsbrd` registra EAPOL, DHCP y DAO; `wisun_nodos.py` lo lista en 2 a 5 minutos |
| IT-02 | `ping -c 100 fd12:3456::…` desde el PC del centro | Menos del 5 % de pérdida |
| IT-03 | Enviar desde el centro al puerto 1234 del nodo | El nodo devuelve el eco |
| IT-04 | `wisun socket_write <id> fd12:3456::b635:22ff:fe98:2361 1234 <reporte>` | El centro lo radica y responde `OK` |
| IT-05 | Punto fuera del alcance directo del centro pero al alcance del repetidor; luego apagar el repetidor | Ruta vía el repetidor (2 saltos); al apagarlo, el punto busca otra ruta o queda sin conexión hasta volver a encenderlo |
| IT-06 | Enviar un reporte desde el portal `EMERGENCIA-LA-ENEA` | El portal pasa de PENDIENTE a CONFIRMADO; el panel lo muestra |
| IT-11 | Desconectar el USB del kit 10 s y volver a conectarlo; arrancar de nuevo cpcd y wsbrd (o esperar a `systemd`) | Los nodos vuelven a unirse sin intervención en los radios |

---

## 5. Registro de resultados

### 5.1 Red de punta a punta en el PC (19 de noviembre de 2026)

Border Router en un PC con Linux y un módulo como RCP conectado por el BRD4002A (921600 con RTS/CTS). Primer nodo (`d0de`, SoC Empty): ping de ~190 ms con 0 % de pérdida.

### 5.2 V1: Border Router en la Raspberry Pi 5 con la HAT (20 y 21 de noviembre de 2026)

Antecedente: esta arquitectura ya no se usa, porque la Pi 5 no era del equipo.

- La HAT usa GPIO12/13 (UART4), no GPIO14/15, y no tiene RTS/CTS. Hubo que hacer un firmware RCP propio (`centro_rcp_hat`).
- `cpcd` y `wsbrd` funcionaron; los nodos se unieron (EAPOL → DHCP → DAO).
- Señal en el centro: -89 a -101 dBm sin antena y -42 a -57 dBm con antena (radios en el mismo lugar).
- Ping a 1 salto: 136–240 ms; a 2 saltos: ~477 ms.
- Primer reporte real por radio el 20-nov a las 23:35; las 13 repeticiones se reconocieron como duplicados.
- Multisalto (21-nov): un repetidor llegaba al centro a través del punto (2 saltos) y, al quitar el punto, se recuperó a 1 salto tras unos minutos.
- Portal del punto → centro → confirmación `OK` y panel por Wi-Fi propio: funcionando.

### 5.3 V2: Border Router con el kit FG25-PK6011A y el PC (4 de diciembre de 2026)

- `cpcd` corriendo desde las 14:12 y `wsbrd` desde las 14:13: `Wi-SUN Border Router is ready`.
- `tun0` activa con `fd12:3456::b635:22ff:fe98:2361/64`.
- Ping al repetidor d0df: **323–365 ms, 0 % de pérdida**.
- Antes de las 14:12 los nodos nuevos no se unían: el kit se desconectaba del USB y la red se reiniciaba. Se resolvió cambiándolo de puerto (defecto 18).

> Pendiente: subir a [`Resultados_Pruebas/`](Resultados_Pruebas/) los registros de consola de cada prueba.

### 5.4 Resumen de mediciones

| Medición | V1 (Pi 5 + HAT) | V2 (kit + PC) |
|---|---|---|
| Ping, 1 salto | 136–240 ms | 323–365 ms (d0df) |
| Ping, 2 saltos | ~477 ms | *Por medir* |
| RSSI en el centro, con antena | -42 a -57 dBm | *Por medir* |
| Tiempo de unión | 2 a 5 minutos | *Por medir* |

**No medido todavía:** potencia de transmisión, alcance en metros, cobertura, throughput y consumo de energía.

---

## 6. Defectos encontrados y corregidos

| # | Versión | Problema | Causa | Solución |
|---|---|---|---|---|
| 1 | PC (19-nov) | cpcd: `secondary seems unresponsive` | VCOM del kit a 115200 sin control de flujo | `serial vcom config speed 921600` + `handshake rtscts` |
| 2 | PC | La clave de vinculación no coincide | El radio tenía otra clave guardada | Borrado total del radio + `--bind ecdh` |
| 3 | Todas | `RPL storage out-of-date` | Almacenamiento viejo de wsbrd | Arrancar una vez con `wsbrd -D` |
| 4 | Todas | Chip medio grabado, `DP read/write failed` | Un `commander rtt connect` abierto bloqueaba el J-Link | Cerrar RTT + `commander device recover` |
| 5 | Pi 4 | CTS (pin 31 / GPIO6) siempre en alto | Falla del lado de la Raspberry | La Pi 4 se usa en el punto, sin RTS/CTS |
| 6 | V1 | HAT: cpcd no respondía en `ttyAMA0` | La HAT usa GPIO12/13 (UART4) | `dtoverlay=uart4-pi5` → `/dev/ttyAMA4` |
| 7 | V1 | HAT: el firmware RCP no respondía | Pines distintos a los de la HAT (PB00/PB01, sin RTS/CTS) | Firmware `centro_rcp_hat.s37` |
| 8 | V1 | Error de compilación sin control de flujo | El driver CPC exige más de 2 buffers RX | `SL_CPC_RX_BUFFER_MAX_COUNT = 6` |
| 9 | V1 | Primer barrido de GPIO "sin conexión" | Prueba no concluyente | Nueva prueba controlada Pi ↔ SWD |
| 10 | V1 | cpcd: `Failed to open key file` | No existía `/root/.cpcd` | `sudo mkdir -p /root/.cpcd` |
| 11 | V1 | Señal débil (-89 a -101 dBm) | HAT sin antena | Antena en el u.FL |
| 12 | Todas | Mensajes del punto cortados | CLI del Socket de 128 bytes | Mensajes cortos. Opción: recompilar con un `SL_CLI_INPUT_BUFFER_SIZE` mayor |
| 13 | Todas | Reportes del punto guardados como "mensajes libres" | El punto usa su propio formato (`\|`, T/C/S) | El centro acepta los dos formatos |
| 14 | Todas | El punto reenviaba cada ~35 s | El centro no respondía | El centro responde `OK\|…\|CR-…` |
| 15 | Todas | `Address already in use` | Otro `centro.py` seguía corriendo | Mensaje claro en el código; `sudo pkill -f centro.py` |
| 16 | Todas | La lista de radios mostraba radios apagados | wsbrd recuerda registros viejos | Ping a cada radio; se muestran solo los conectados |
| 17 | Todas | `neighbor not found` tras reiniciar wsbrd | El centro aún no había vuelto a oír a los radios | Esperar 2 a 5 minutos y no reiniciar seguido |
| 18 | **V2** | cpcd termina con "I/O error" y los nodos nuevos no se unen | El kit se desconectaba del USB; cpcd y wsbrd caían y la red se reiniciaba | Cambiar el kit de puerto y no tocar sus pines. Diagnóstico: `journalctl -k \| grep "USB disconnect"` |
| 19 | **V2** | Al reconectar, el kit aparece como `ttyACM1` | Linux reasigna el número del puerto | Usar la ruta fija `/dev/serial/by-id/…` en `cpcd.conf` |
| 20 | PC | wsbrd no arranca | Faltaba `/var/lib/wsbrd` | Crearla con dueño `wisun:wisun` |
