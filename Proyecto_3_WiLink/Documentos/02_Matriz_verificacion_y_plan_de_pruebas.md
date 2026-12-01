# Documento 2 — Matriz de verificación y plan de pruebas

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026
Integrantes y roles: ver [Documento 4](04_Declaracion_participacion.md).

**Contenido:** [1. Estrategia](#1-estrategia-de-verificación) · [2. Matriz](#2-matriz-de-verificación) · [3. Casos unitarios](#3-casos-de-prueba-unitarios) · [4. Casos de integración](#4-casos-de-prueba-de-integración) · [5. Registro de resultados](#5-registro-de-resultados) · [6. Defectos encontrados](#6-defectos-encontrados-y-corregidos)

---

## 1. Estrategia de verificación

Las pruebas se ejecutan por capas. No se pasa a la capa siguiente sin aprobar la anterior:

1. **Radios aislados:** grabación y verificación del firmware, identificación (EUI-64), consola del SoC Socket.
2. **Enlace SBC ↔ microcontrolador:** UART y CPC en el centro; consola UART en el punto.
3. **Red Wi-SUN:** Border Router listo, unión de nodos, ping, UDP en los dos sentidos, multisalto y recuperación.
4. **Software del centro:** formatos, duplicados, prioridades, base de datos y API, con el simulador `probar.py` y sin radios.
5. **Integración de extremo a extremo:** portal del punto → malla → centro → confirmación → panel.
6. **Producto:** bring-up, factory reset, arranque autónomo, instrumentación soft y uso por personas no expertas.

### 1.1 Herramientas de inspección

| Herramienta | Para qué se usa |
|---|---|
| **Simplicity Commander** (`device info`, `flash`, `verify`, `readmem`, `rtt connect`) | Identificar radios, grabar y verificar firmware, leer los registros GPIO del EFR32FG25 por SWD |
| Registro de **wsbrd** (`trace = 15.4,icmp,dhcp,rpl,mpl,drop`) | Unión de nodos, rutas RPL y tramas recibidas |
| D-Bus de wsbrd (`busctl`) | Lista de nodos y padres RPL (lo usan `wisun_nodos.py` y `red.py`) |
| `ping` (desde la Pi 5) y `wisun ping` (desde el radio) | Alcanzabilidad y latencia |
| `pinctrl` / sysfs en la Pi + lectura SWD | Barrido de pines para identificar la UART de la HAT |
| `probar.py` | Simulador de punto de acceso: 11 mensajes de prueba |
| `curl` y el navegador | API y panel |
| `unittest` / `pytest` | *Pendiente:* pruebas unitarias automáticas del software del centro |
| `valgrind`, `systemtap`, `/proc`, `ss`, `ip -s link` | *Pendiente:* instrumentación soft (memoria, CPU, canal de red, puertos) |

### 1.2 Registro

Cada prueba guarda su evidencia en [`Resultados_Pruebas/`](Resultados_Pruebas/) con su identificador, y se actualiza la columna *Estado* de la matriz.

---

## 2. Matriz de verificación

**Implementa** = persona que desarrolló la función. **Prueba** = persona que la verificó. *Pendiente de completar con el equipo.*

| ID | Requerimiento | Prueba | Herramienta | Implementa | Prueba | Estado | Evidencia |
|---|---|---|---|---|---|---|---|
| UT-RF-01 | — | Grabar y verificar `centro_rcp_hat.s37` en la HAT | Commander `flash` + `verify` | | | ✅ Aprobada (20-nov) | *pendiente* |
| UT-RF-02 | — | Grabar y verificar `nodo_soc_socket_uart.s37` en los módulos | Commander | | | ✅ Aprobada | *pendiente* |
| UT-RF-03 | RF-03 | Consola del SoC Socket: `wisun get wisun` → `Operational (5)` | Adaptador USB-UART / Pi 4 | | | ✅ Aprobada | *pendiente* |
| UT-SBC-01 | RF-02 | Identificar la UART de la HAT (barrido de pines Pi ↔ SWD) | `pinctrl` + Commander `readmem` | | | ✅ Aprobada (20-nov) | *pendiente* |
| UT-SBC-02 | RF-02 | `cpcd` en `/dev/ttyAMA4` conecta con el RCP (`Secondary CPC v4.9.2`) | Registro de cpcd | | | ✅ Aprobada | *pendiente* |
| UT-SBC-03 | RF-02 | Vinculación ECDH (`--bind ecdh` → `Binding successful`) | cpcd | | | ✅ Aprobada | *pendiente* |
| UT-SBC-04 | RF-01 | `wsbrd` arranca: `Wi-SUN Border Router is ready` | Registro de wsbrd | | | ✅ Aprobada | *pendiente* |
| UT-SW-01 | RF-05 | Formatos completo, corto y libre; códigos T/C/S | `probar.py` | | | ✅ Aprobada | *pendiente* |
| UT-SW-02 | RF-07 | Duplicado = mismo punto + turno + contenido; turno repetido con otro contenido = reporte nuevo con aviso | `probar.py` | | | ✅ Aprobada | *pendiente* |
| UT-SW-03 | RF-07 | Aviso de turnos faltantes (7 → 9 avisa "falta el 8") | `probar.py` | | | ✅ Aprobada | *pendiente* |
| UT-SW-04 | RF-05 | Prioridad: C3/C4 suben un nivel | `probar.py` | | | ✅ Aprobada | *pendiente* |
| UT-SW-05 | RNF-04 | El panel escapa el HTML recibido | Navegador | | | ✅ Aprobada | *pendiente* |
| UT-SW-06 | — | Un solo receptor en el UDP 1234 (mensaje claro si el puerto está ocupado) | Terminal | | | ✅ Aprobada | *pendiente* |
| UT-SW-07 | RF-05..08 | Pruebas unitarias automáticas de `formato.py` y `almacen.py` | `unittest` | | | ⏳ Pendiente | |
| IT-01 | RF-01 | Unión de un nodo: EAPOL → DHCPv6 → RPL DAO | Registro de wsbrd, `wisun_nodos.py` | | | ✅ Aprobada (20-nov) | *pendiente* |
| IT-02 | RF-01 | Ping del centro a los nodos (1 salto: 136–240 ms) | `ping` | | | ✅ Aprobada | *pendiente* |
| IT-03 | RF-04 | UDP centro → nodo: eco en el puerto 1234 | `wisun socket_*` | | | ✅ Aprobada | *pendiente* |
| IT-04 | RF-04, RF-05 | UDP nodo → centro: reporte real con radicado | Consola de `centro.py` | | | ✅ Aprobada (20-nov 23:35) | *pendiente* |
| IT-05 | RF-04, RNF-05 | Multisalto: repetidor → punto → centro (2 saltos, ~477 ms) y recuperación a 1 salto al quitar el punto | `wisun_nodos.py`, `ping` | | | ✅ Aprobada (21-nov) | *pendiente* |
| IT-06 | RF-06 | Portal del punto → centro → `OK\|ENEA\|turno\|CR-NNNN` → CONFIRMADO | Portal + panel | | | ✅ Aprobada | *pendiente* |
| IT-07 | RF-08 | Cambios de estado desde el panel (verificar → despachar → en sitio → atendido) | Navegador + `GET /api/historial` | | | ✅ Aprobada | *pendiente* |
| IT-08 | RF-09 | El panel muestra solo los radios en línea (ping cada 60 s) | Panel, pestaña Red | | | ✅ Aprobada | *pendiente* |
| IT-09 | RF-10 | Panel por el Wi-Fi `BOMBEROS-CENTRO` desde un celular | Celular | | | ✅ Aprobada | *pendiente* |
| IT-10 | RNF-02 | Arranque autónomo con `systemd` (cpcd → wsbrd → centro.py) y reinicio ante fallas | `systemctl`, `journalctl` | | | ⏳ Pendiente | |
| BU-01 | RF-11 | **Bring-up:** configuración inicial de un equipo nuevo siguiendo el manual | *Por definir* | | | ⏳ Pendiente | |
| FR-01 | RF-12 | **Factory reset:** el equipo vuelve al estado de bring-up | *Por definir* | | | ⏳ Pendiente | |
| FR-02 | RF-12 | Bring-up de nuevo después del factory reset | *Por definir* | | | ⏳ Pendiente | |
| SE-01 | RF-13 | **Sensado / actuación** de la variable física | *Por definir* | | | ⏳ Pendiente | |
| IS-01 | RF-14 | **Instrumentación:** memoria y CPU de los procesos del centro | `/proc`, `valgrind` | | | ⏳ Pendiente | |
| IS-02 | RF-14 | **Instrumentación:** uso del canal (bytes de entrada y salida de `tun0` y `wlan0`, puertos en uso) | `ip -s link`, `ss` | | | ⏳ Pendiente | |
| IS-03 | RF-14 | **Instrumentación:** acceso a periféricos (UART4, UART3) | `systemtap` / `strace` | | | ⏳ Pendiente | |
| IT-11 | — | Prueba en línea punto → repetidor → centro, separados solo por distancia | `wisun_nodos.py` | | | ⏳ Pendiente | |

---

## 3. Casos de prueba unitarios

### 3.1 Radios EFR32FG25

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-RF-01/02 | `commander device info` (comprobar los últimos 4 caracteres del ID) → `commander flash` → `commander verify` | Verificación exitosa en el radio correcto |
| UT-RF-03 | Abrir la consola a 115200 y ejecutar `wisun get wisun` | `join_state = Operational (5)` |

### 3.2 Enlace SBC ↔ radio

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-SBC-01 | La Pi lleva cada GPIO a bajo, uno por uno, mientras se leen todos los pines del radio por SWD | Solo GPIO12 → PB01 y GPIO13 → PB00 cambian |
| UT-SBC-02 | `sudo cpcd --conf /usr/local/etc/cpcd-hat.conf` | `Daemon startup was successful` |
| UT-SBC-03 | `sudo cpcd --conf … --bind ecdh` | `Binding successful` |
| UT-SBC-04 | `sudo wsbrd -F /etc/wsbrd.conf` | `Wi-SUN Border Router is ready` |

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
| IT-02 | `ping fd12:3456::…` desde la Pi 5 | 0 % de pérdida |
| IT-03 | `wisun udp_client` en el nodo; enviar desde el centro al puerto 1234 | El nodo devuelve el eco |
| IT-04 | `wisun socket_write <id> fd12:3456::da7a:3bff:fe3d:ca11 1234 <reporte>` | El centro lo radica y responde `OK` |
| IT-05 | Repetidor en alcance solo del punto; luego apagar el punto | Ruta vía el punto (2 saltos); luego directa al centro |
| IT-06 | Enviar un reporte desde el portal `EMERGENCIA-LA-ENEA` | El portal pasa de PENDIENTE a CONFIRMADO; el panel lo muestra |

---

## 5. Registro de resultados

### 5.1 Red de punta a punta en el PC (19 de noviembre de 2026)

Border Router en un PC con Linux y el RCP conectado por el BRD4002A (921600 con RTS/CTS). Primer nodo (`d0de`, SoC Empty): `ping6` de ~190 ms con 0 % de pérdida.

### 5.2 Border Router en la Raspberry Pi 5 con la HAT (20 de noviembre de 2026)

- Barrido de pines (UT-SBC-01): la HAT usa GPIO12/13 (UART4), no GPIO14/15, y no tiene RTS/CTS.
- `cpcd` conectó a 115200 (`Secondary CPC v4.9.2`, `Secondary APP v2.20.1`); vinculación ECDH correcta.
- `wsbrd` 2.10.3: `Wi-SUN Border Router is ready`. El nodo `d0df` se unió.
- Señal sin antena: -89 a -101 dBm. Con antena en el u.FL: **-42 a -57 dBm** (radios en el mismo lugar).
- Primer reporte real por radio a las 23:35 (radicado 1); las 13 repeticiones se reconocieron como duplicados.

### 5.3 Malla multisalto (21 de noviembre de 2026)

Con el punto encendido, el repetidor `d0e1` llegaba al centro **a través del punto** (2 saltos, ~477 ms). Al quitar el punto, el repetidor perdió el ping durante unos minutos (recuperación de RPL) y luego llegó **directo al centro**.

### 5.4 Resumen de mediciones

| Medición | Resultado |
|---|---|
| Ping del centro a los nodos, 1 salto | 136–240 ms |
| Ping, 2 saltos | ~477 ms |
| RSSI en el centro, con antena | -42 a -57 dBm |
| Tiempo de unión tras reiniciar `wsbrd` | 2 a 5 minutos |

**No medido todavía:** potencia de transmisión, alcance en metros, cobertura, throughput y consumo de energía.

> Pendiente: subir a [`Resultados_Pruebas/`](Resultados_Pruebas/) los registros de consola de cada prueba.

---

## 6. Defectos encontrados y corregidos

| # | Problema | Causa | Solución |
|---|---|---|---|
| 1 | cpcd: `secondary seems unresponsive` (PC) | VCOM del kit a 115200 sin control de flujo | `serial vcom config speed 921600` + `handshake rtscts` |
| 2 | La clave de vinculación no coincide | El radio tenía otra clave guardada | Borrado total del radio + `--bind ecdh` |
| 3 | `RPL storage out-of-date` | Almacenamiento viejo de wsbrd | Arrancar una vez con `wsbrd -D` |
| 4 | Chip medio grabado, `DP read/write failed` | Un `commander rtt connect` abierto bloqueaba el J-Link | Cerrar RTT + `commander device recover` |
| 5 | Pi 4: CTS (pin 31 / GPIO6) siempre en alto | Falla del lado de la Raspberry | La Pi 4 pasó a punto de acceso (sin RTS/CTS) |
| 6 | HAT: cpcd no respondía en `ttyAMA0` | La HAT usa GPIO12/13 (UART4) | `dtoverlay=uart4-pi5` → `/dev/ttyAMA4` |
| 7 | HAT: el firmware RCP no respondía | Pines del firmware distintos a los de la HAT (PB00/PB01, sin RTS/CTS) | Nuevo firmware `centro_rcp_hat.s37` |
| 8 | Error de compilación sin control de flujo | El driver CPC exige más de 2 buffers RX | `SL_CPC_RX_BUFFER_MAX_COUNT = 6` |
| 9 | Primer barrido de GPIO "sin conexión" | Prueba no concluyente (pull-ups y pull-downs sin controlar) | Nueva prueba: la Pi lleva cada GPIO a bajo mientras se lee el radio por SWD |
| 10 | cpcd: `Failed to open key file` | No existía `/root/.cpcd` | `sudo mkdir -p /root/.cpcd` |
| 11 | Señal débil (-89 a -101 dBm) | HAT sin antena | Antena en el u.FL |
| 12 | Mensajes del punto cortados | CLI del Socket de 128 bytes | Mensajes cortos. Opción: recompilar con un `SL_CLI_INPUT_BUFFER_SIZE` mayor |
| 13 | Reportes del punto guardados como "mensajes libres" | El punto usa su propio formato (`\|`, T/C/S) | El centro acepta los dos formatos |
| 14 | El punto reenviaba cada ~35 s | El centro no respondía | El centro responde `OK\|…\|CR-…` |
| 15 | `Address already in use` | Otro `centro.py` seguía corriendo | Mensaje claro en el código; `sudo pkill -f centro.py` |
| 16 | La lista de radios mostraba radios apagados | wsbrd recuerda registros viejos | Ping a cada radio; se muestran solo los conectados |
| 17 | `neighbor not found` tras reiniciar wsbrd | El centro aún no había vuelto a oír a los radios | Esperar 2 a 5 minutos y no reiniciar seguido |
