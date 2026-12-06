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
2. **Enlace computador ↔ microcontrolador:** USB/UART + CPC entre el PC con Linux y el kit en el centro; consola UART entre la Raspberry Pi 4 y su radio en el punto.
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
| UT-RF-02 | — | Grabar y verificar `nodo_socket.s37` en los WS8858FLS (d0de, d0df, d117) | Commander | | | ⏳ Por documentar | |
| UT-RF-03 | RF-03 | Consola del SoC Socket: `wisun get wisun` → `Operational (5)` | Consola UART | | | ⏳ Por repetir (✅ en V1) | |
| UT-SBC-01 | RF-02 | El PC ve el kit por una ruta fija (`/dev/serial/by-id/…`) | `ls`, `journalctl -k` | | | ⏳ Por documentar | |
| UT-SBC-02 | RF-02 | `cpcd` conecta con el RCP a 921600 con RTS/CTS | Registro de cpcd | | | ✅ Funcionando (4-dic) | *pendiente* |
| UT-SBC-03 | RF-02 | Vinculación ECDH (`--bind ecdh` → `Binding successful`) | cpcd | | | ✅ Hecha (V2) | *pendiente* |
| UT-SBC-04 | RF-01 | `wsbrd` arranca: `Wi-SUN Border Router is ready` y `tun0` con `fd12:3456::b635:22ff:fe98:2361` | Registro de wsbrd, `ip addr` | | | ✅ Funcionando (4-dic) | *pendiente* |
| UT-SBC-05 | RF-03 | La Raspberry Pi 4 envía y recibe por UART3 con su radio (`[Socket created: N]`, `socket_write`, `socket_read`) | Registro de `gt-mesh`, `picocom` | | | ✅ Aprobada (4-dic) | *pendiente* |
| UT-PT-01 | RF-03, RF-06 | Autoprueba aislada del programa del punto (`mesh-selftest.sh`): base, backend y registro propios, con simulador del radio y del centro; falla si no hay confirmación | `mesh-selftest.sh`, `mesh_sim.py` | | | ✅ 26/26 (4-dic) | *pendiente* |
| UT-PT-02 | RF-06 | El punto pasa a `rechazado` (sin reintentar) un reporte que recibe `ERR\|…` del centro real | Registro de `gt-mesh`, base de la Pi | | | ⏳ Pendiente | |
| UT-SW-01 | RF-05 | Formatos completo, corto y libre; códigos T/C/S | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-02 | RF-07 | Duplicado = mismo punto + turno + contenido; turno repetido con otro contenido = reporte nuevo con aviso | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-03 | RF-07 | Aviso de turnos faltantes (7 → 9 avisa "falta el 8") | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-04 | RF-05 | Prioridad: C3/C4 suben un nivel | `probar.py` | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-05 | RNF-04 | El panel escapa el HTML recibido | Navegador | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-06 | — | Un solo receptor en el UDP 1234 (mensaje claro si el puerto está ocupado) | Terminal | | | ⏳ Por repetir (✅ en V1) | |
| UT-SW-07 | RF-05..08 | Pruebas unitarias automáticas de `formato.py` y `almacen.py` | `unittest` | | | ⏳ Pendiente | |
| IT-01 | RF-01 | Unión de un nodo: EAPOL → DHCPv6 → RPL DAO | Registro de wsbrd, `wisun_nodos.py` | | | ⏳ Por documentar | |
| IT-02 | RF-01 | Ping del centro a cada radio | `ping` | | | ✅ d0df: 323–365 ms, 0 %; d0de (punto): 5/5, ~2,3 s (4-dic) | *pendiente* |
| IT-03 | RF-04 | UDP centro → nodo: eco en el puerto 1234 | `nc`, consola del nodo | | | ⏳ Por repetir (✅ en V1) | |
| IT-04 | RF-04, RF-05 | UDP nodo → centro: reporte real con radicado | Consola de `centro.py`, base del centro | | | ✅ 7 de 7 con radicado (4-dic) | *pendiente* |
| IT-05 | RF-04, RNF-05 | Multisalto: punto → repetidor → centro (2 saltos) y recuperación al apagar el repetidor | `wisun_nodos.py`, `ping` | | | ⚠️ Parcial (4-dic): el punto siguió eligiendo el enlace directo | *pendiente* |
| IT-06 | RF-06 | Celular → portal `RED-EMERGENCIA-GT01` → Pi 4 → malla → centro → `OK\|LANUBIA\|turno\|CR-NNNN` → `synced` | Portal, base de la Pi, panel | | | ✅ NUBIA-000007 → CR-0007 en ~72 s (4-dic) | *pendiente* |
| IT-12 | RF-06, RF-07 | Reintentos con enlace débil: el punto reenvía el texto idéntico hasta recibir `OK` y el centro no duplica | Registro de `gt-mesh`, columna `recepciones` del centro | | | ✅ 7/7 confirmados; NUBIA-000005 llegó 2 veces → mismo CR-0004 (4-dic) | *pendiente* |
| IT-13 | RNF-02 | Arranque autónomo del punto: al encender la Pi 4, `gt-backend` y `gt-mesh` arrancan solos y el portal responde | `systemctl`, `journalctl` | | | ⏳ Pendiente | |
| IT-07 | RF-08 | Marcar un reporte como **visto** en el panel: pasa de "Emergencias sin ver" a "Ya vistas" y queda en el historial | Navegador, registro de `centro.py`, tabla `historial` de `reportes.db` | | | ⏳ Por repetir (en V1 se probó el panel anterior, con más estados) | |
| IT-08 | RF-09 | El panel muestra solo los radios en línea (ping cada 60 s) | Panel, bloque "Radios en la red" | | | ⏳ Por repetir (✅ en V1) | |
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
| RB-01 | RF-06, RF-07 | Corte del centro con 3 reportes en cola en el punto: al volver, llegan todos y sin duplicados | Registro de `centro.py`, `ver.py`, registro de `gt-mesh` | | | ⏳ Pendiente | |
| RB-02 | RF-03, RF-04 | Reinicio del radio del punto: el punto vuelve a abrir el socket y el siguiente reporte llega | Registro de `gt-mesh` | | | ⏳ Pendiente | |
| RB-03 | RF-05 | Reporte con un detalle de 120 caracteres: se corta de forma predecible y el centro no falla | Registro de `centro.py`, panel | | | ⏳ Pendiente | |
| RB-04 | RF-05, RNF-04 | Mensajes mal formados (`LANUBIA\|abc`, vacío, binario): `ERR` o mensajes libres, sin caídas | Registro de `centro.py` | | | ⏳ Pendiente | |
| RB-05 | RF-07 | Ráfaga de 20 reportes en 1 minuto: llegan todos, sin avisos falsos de turnos faltantes | Registro de `centro.py`, `ver.py` | | | ⏳ Pendiente | |
| RB-06 | RNF-02, RNF-05 | Estabilidad: 1 hora con un reporte por minuto (60 de 60) y memoria estable | Registro de `centro.py`, `top`, `/proc` | | | ⏳ Pendiente | |
| ME-01 | — | Señal (RSSI) y pérdida según la distancia, con y sin línea de vista | `medir_alcance.py`, registro de wsbrd | | | ⏳ Datos parciales (4-dic, sección 5.4) | |
| ME-02 | — | Latencia a 1 y 2 saltos (`ping -c 100`) | `ping` | | | ⏳ Pendiente | |
| ME-03 | RNF-05 | Tiempo de unión de un nodo y de recuperación de RPL (3 repeticiones cada uno) | Cronómetro, registro de wsbrd | | | ⏳ 1 medición: punto `Operational` en 82–108 s (4-dic) | |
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

### 3.2 Enlace computador ↔ radio

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-SBC-01 | `ls -l /dev/serial/by-id/` con el kit conectado | Aparece la ruta del J-Link del kit |
| UT-SBC-02 | `sudo cpcd --conf /usr/local/etc/cpcd.conf` | Muestra la versión CPC/APP del secundario, sin errores de E/S |
| UT-SBC-03 | `sudo cpcd --conf … --bind ecdh` | `Binding successful` |
| UT-SBC-04 | `sudo wsbrd -F /etc/wsbrd.conf`, luego `ip -br addr show tun0` | `Wi-SUN Border Router is ready` y `tun0` con la dirección del centro |
| UT-SBC-05 | Consola UART3 de la Pi 4 con el radio del punto (con `gt-mesh` detenido) | El radio responde a `wisun get wisun` |

### 3.3 Software del centro

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| UT-SW-01..04 | `python3 herramientas/probar.py` contra `centro.py` en marcha | Cada uno de los 11 mensajes recibe la respuesta esperada (`OK`, `ERR` o ninguna) |
| UT-SW-05 | Enviar un reporte con `<script>` en el detalle | El panel lo muestra como texto |
| UT-SW-06 | Lanzar un segundo `centro.py` | Termina con un mensaje claro de puerto ocupado |

---

## 4. Casos de prueba de integración

| ID | Procedimiento | Criterio de aceptación |
|---|---|---|
| IT-01 | Encender un nodo con el centro listo | `wsbrd` registra EAPOL, DHCP y DAO; `wisun_nodos.py` lo lista en 2 a 5 minutos |
| IT-02 | `ping -c 100 fd12:3456::…` desde el PC del centro | Menos del 5 % de pérdida |
| IT-03 | Enviar desde el centro al puerto 1234 del nodo (`nc -6 -u`); el firmware `nodo_socket` trae un servidor de eco UDP en ese puerto | El nodo devuelve el mismo texto |
| IT-04 | `wisun socket_write <id> fd12:3456::b635:22ff:fe98:2361 1234 <reporte>` | El centro lo radica y responde `OK` |
| IT-05 | Punto fuera del alcance directo del centro pero al alcance del repetidor; luego apagar el repetidor | Ruta vía el repetidor (2 saltos); al apagarlo, el punto busca otra ruta o queda sin conexión hasta volver a encenderlo |
| IT-06 | Enviar un reporte desde un celular conectado a `RED-EMERGENCIA-GT01` | El reporte pasa a `synced` en la Pi con su radicado, y el panel del centro lo muestra |
| IT-12 | Enviar varios reportes con el enlace débil y contrastar los intentos de la Pi con la columna `recepciones` del centro | Todos se confirman; ningún reporte se guarda dos veces |
| IT-13 | Apagar y encender la Pi 4 | `gt-backend` y `gt-mesh` arrancan solos y el portal responde |
| IT-11 | Desconectar el USB del kit 10 s y volver a conectarlo; arrancar de nuevo la red con `sudo systemctl start wisun-borderrouter` | Los nodos vuelven a unirse sin intervención en los radios |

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

### 5.4 V2: punto GT01 «LaNubia» → centro (4 de diciembre de 2026)

**Montaje:** Raspberry Pi 4 con el radio d0de (punto GT01 «LaNubia», Wi-Fi `RED-EMERGENCIA-GT01`), repetidor d0df y centro V2. En la Pi corren `gt-backend` (portal y API) y `gt-mesh` (`mesh.py`, que le dicta los reportes al radio).

**Cambios en la Pi antes de la prueba** (respaldados con `.bak-20261204`): `mesh.py` pasó a enviar el formato del [Documento 3](03_Protocolo_Punto_Centro.md) (antes mandaba JSON y el centro no respondía), a reconocer `OK`/`ERR`, a llevar la cuenta de sus sockets y a reintentar con espera creciente. La autoprueba `mesh-selftest.sh` ahora corre aislada y dio **26/26 OK** (UT-PT-01).

**Resultado (IT-04, IT-06, IT-12): los 7 reportes llegaron al centro y la Pi recibió su radicado.**

| Reporte | Situación | Radicado | Intentos (Pi) | Recepciones (centro) |
|---|---|---|---|---|
| NUBIA-000001 | T1 | CR-0005 | 2 | 1 |
| NUBIA-000002 | T2 | CR-0001 | 1 | 1 |
| NUBIA-000003 | T2 | CR-0002 | 1 | 1 |
| NUBIA-000004 | T1 | CR-0003 | 1 | 1 |
| NUBIA-000005 | T4 | CR-0004 | 2 | **2** |
| NUBIA-000006 | T6 | CR-0006 | 4 | 1 |
| **NUBIA-000007** (desde un celular) | T2 | **CR-0007** | 2 | 1 |

- **Duplicados:** NUBIA-000005 llegó 2 veces; el centro ya lo había guardado con el primer datagrama y al reintento le devolvió el mismo CR-0004, sin duplicar.
- **Pérdidas:** 7 de los 14 envíos necesitaron reintento. NUBIA-000006 llegó al 4.º intento. Los reintentos (1, 2, 4… min) recuperaron todo.
- **Respuestas tardías:** el `OK` de NUBIA-000007 que leyó la Pi era la respuesta del **primer** envío, que tardó más de 20 s; el reintento nunca llegó al centro. Por eso la espera se subió a 40 s.
- **Desde el celular (NUBIA-000007):** portal → `POST /api/reports` → centro (desde `fd12:3456::4e97:a1ff:fe68:d0de`, en el primer datagrama) → CR-0007, visible en el panel como "sin ver". El reporte quedó `synced` en la Pi unos 72 s después de crearse.
- **Enlace de radio:** el punto habla directo con el centro en **−93 dBm**, cerca del límite; el ping tardó entre 0,1 y 5,7 s.

**Intento de multisalto con d0df (IT-05, parcial):**
- d0df se acercó al punto: desde el centro pasó de −17 dBm a −67/−73 dBm, con ping 5/5 (~150 ms).
- El radio del punto se reconectó con `wisun disconnect` + `wisun join_fan11` y llegó a `Operational (5)` en 82–108 s (`wisun reset` no se usó porque borra la configuración).
- **Volvió a escoger al centro como padre**, no a d0df: para RPL el enlace directo, aunque débil, sale más barato que el camino de 2 saltos. Después de reconectarse, el punto quedó en −91/−96 dBm, con ping 5/5 y ~2,3 s.
- El firmware del radio no muestra vecinos ni su señal, solo el padre (`ip_address_primary_parent`).
- Opciones pendientes: acercar más d0df al punto; probar con `wisun mac_deny` de la MAC del centro **sin `save`**; o subir la sensibilidad mínima del radio en el firmware (`sl_wisun_set_phy_sensitivity`), con el riesgo de que el punto no pueda hablar directo con el centro si d0df cae.

> Pendiente: subir a [`Resultados_Pruebas/`](Resultados_Pruebas/) los registros de consola de cada prueba.

### 5.5 Resumen de mediciones

| Medición | V1 (Pi 5 + HAT) | V2 (kit + PC) |
|---|---|---|
| Ping, 1 salto | 136–240 ms | d0df cerca del centro: 323–365 ms; d0df a −67/−73 dBm: ~150 ms; punto d0de a −91/−96 dBm: ~2,3 s (0,1–5,7 s) |
| Ping, 2 saltos | ~477 ms | *Por medir* (el punto no tomó la ruta por d0df) |
| RSSI en el centro, con antena | -42 a -57 dBm | d0df: −17 dBm (al lado) y −67/−73 dBm (lejos); punto d0de: −91 a −96 dBm |
| Tiempo de unión | 2 a 5 minutos | Punto, tras `join_fan11`: 82–108 s |
| Reportes confirmados | — | 7 de 7; 7 de 14 envíos con reintento |
| Tiempo hasta la confirmación (celular) | — | ~72 s (NUBIA-000007) |

**No medido todavía:** potencia de transmisión, alcance en metros, cobertura, capacidad (reportes por minuto) y consumo de energía.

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
| 12 | Todas | Mensajes del punto cortados | Consola del SoC Socket de 128 caracteres | Firmware `nodo_socket.s37` recompilado con `SL_CLI_INPUT_BUFFER_SIZE = 256` (4-dic), grabado en d0de, d0df y d117 |
| 13 | Todas | Reportes del punto guardados como "mensajes libres" | El punto usa su propio formato (`\|`, T/C/S) | El centro acepta los dos formatos |
| 14 | Todas | El punto reenviaba cada ~35 s | El centro no respondía | El centro responde `OK\|…\|CR-…` |
| 15 | Todas | `Address already in use` | Otro `centro.py` seguía corriendo | Mensaje claro en el código; `sudo pkill -f centro.py` |
| 16 | Todas | La lista de radios mostraba radios apagados | wsbrd recuerda registros viejos | Ping a cada radio; se muestran solo los conectados |
| 17 | Todas | `neighbor not found` tras reiniciar wsbrd | El centro aún no había vuelto a oír a los radios | Esperar 2 a 5 minutos y no reiniciar seguido |
| 18 | **V2** | cpcd termina con "I/O error" y los nodos nuevos no se unen | El kit se desconectaba del USB; cpcd y wsbrd caían y la red se reiniciaba | Cambiar el kit de puerto y no tocar sus pines. Diagnóstico: `journalctl -k \| grep "USB disconnect"` |
| 19 | **V2** | Al reconectar, el kit aparece como `ttyACM1` | Linux reasigna el número del puerto | Usar la ruta fija `/dev/serial/by-id/…` en `cpcd.conf` |
| 20 | PC | wsbrd no arranca | Faltaba `/var/lib/wsbrd` | Crearla con dueño `wisun:wisun` |
| 21 | **V2, punto** | El centro no respondía a la Pi | La Pi enviaba JSON | `mesh.py` envía el formato `PUNTO\|turno\|Tn\|Cn\|…` del Documento 3 |
| 22 | **V2, punto** | La Pi reenviaba aunque el centro sí había respondido | Respuestas de más de 20 s por el enlace débil | Espera subida a 40 s (`GT_MESH_ACK_WAIT=40`) |
| 23 | **V2, punto** | Sockets huérfanos y barrido de 1 a 160 al arrancar | La Pi no llevaba la cuenta de sus sockets | `mesh-sockets.json`; al arrancar cierra los propios, nunca el servidor UDP del radio; si el radio dice `invalid socket`, abre otro |
| 24 | **V2, punto** | El tipo B del punto se convertía en T5 | En el centro `B` significa "a salvo" y el portal no tiene tipo B | Se quitó B→T5; B o desconocido → T6 |
| 25 | **V2, punto** | Las respuestas no siempre se detectaban | Se descartaba lo que llegaba entre comandos | Se lee todo, y `OK`/`ERR` solo cuentan al inicio de una línea (el eco no cuenta) |
| 26 | **V2** | **Abierto:** enlace punto → centro en −93 dBm, con pérdidas y latencias de hasta 5,7 s | Distancia u obstáculos | Mitigado con reintentos. Pendiente mejorar el enlace (antena, ubicación o que el punto use d0df) |
| 27 | **V2** | **Abierto:** el punto no usa el repetidor d0df | RPL prefiere el enlace directo | Ver las opciones de la sección 5.4 |
| 28 | **V2, punto** | **Abierto:** el reloj de la Pi va ~85 min atrasado | La Pi no tiene RTC ni acceso a NTP | No afecta la entrega (el centro usa su hora). Pendiente: NTP desde el PC del centro (por ejemplo, chrony) |
| 29 | **V2, punto** | **Abierto:** el panel de la Pi muestra "—" en clientes del AP | `main.py` consulta `iw dev SoftAp0` y la interfaz es `wlan0` | Corregir el nombre de la interfaz |
| 30 | **V2, punto** | **Abierto:** el Wi-Fi del punto quedó abierto y los usuarios del panel de la Pi siguen con las contraseñas iniciales del prototipo | Decisión para las pruebas | Cambiar las contraseñas antes de una demostración pública |
| 31 | **V2, punto** | **Abierto:** con la cola vacía, `gt-mesh` cierra y abre su socket cada ~2 min | `GT_MESH_REOPEN_AFTER=25` ciclos | Inofensivo, pero llena el registro |
