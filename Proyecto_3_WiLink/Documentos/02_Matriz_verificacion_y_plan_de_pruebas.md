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
| `unittest` | Pruebas unitarias automáticas del centro y del punto de acceso ([sección 2.4](#24-pruebas-unitarias-automáticas)) |
| `top`, `/proc`, `ss`, `ip -s link`, `strace`, `valgrind`, `systemtap` | *Pendiente:* instrumentación soft (memoria, CPU, canal de red, puertos, periféricos) |

### 1.2 Registro

Cada prueba guarda su evidencia en [`Resultados_Pruebas/`](Resultados_Pruebas/) con su identificador, y se actualiza la columna *Estado* de la matriz.

---

## 2. Matriz de verificación

Esta sección sigue el manual de ingeniería de sistemas de la NASA y la guía de INCOSE: cada requisito (misión → sistema → subsistema) tiene un criterio de aceptación medible, un método de verificación y las pruebas que lo cubren. Los identificadores de prueba (UT, IT, RB, ME, BU, FR, IS, CA, SG) son los de las secciones 3 y 4 y de la [guía de ejecución](Guia_ejecucion_pruebas.md). Los resúmenes de campo de la Pi y el código de las pruebas automáticas están en [`Codigo/Punto_Acceso_RPi4`](../Codigo/Punto_Acceso_RPi4/) y [`Codigo/Centro_PC`](../Codigo/Centro_PC/).

### 2.1 Cómo se lee esta matriz

La estructura sigue el manual de ingeniería de sistemas de la NASA (Apéndices C y D) y la guía de INCOSE para escribir requisitos:

- Cada requisito usa **«debe»**, expresa una sola idea y dice **qué** se necesita, no cómo se hace.
- Cada requisito tiene un **criterio de aceptación medible** y un **método de verificación**.
- Cada requisito **apunta a su requisito padre**: misión → sistema → subsistema.
- Cada requisito **indica de dónde sale** (columna *Origen*): el requisito RF/RNF del Documento 1, el contrato del Documento 3 o la tarea de campo de la Pi.
- Los valores que todavía no se han decidido se marcan **TBD**, con responsable, en la sección 2.6.

#### 2.1.1 Identificadores

| Prefijo | Nivel | Ejemplo |
|---|---|---|
| `WL-MIS-nn` | Misión: lo que WILINK debe lograr para el ciudadano y para Bomberos | WL-MIS-01 |
| `WL-SIS-nn` | Sistema: la red, el centro y el punto como un todo | WL-SIS-03 |
| `WL-CEN-nn` | Subsistema **centro de mando** (PC + kit) | WL-CEN-04 |
| `WL-PUN-nn` | Subsistema **punto de acceso** (Pi 4 + radio) | WL-PUN-02 |
| `UT-…`, `IT-…`, `SG-…`, etc. | Pruebas (ver la [guía](Guia_ejecucion_pruebas.md)) | IT-06 |

#### 2.1.2 Métodos de verificación

| Código | Método | Cuándo se usa | Ejemplo en WILINK |
|---|---|---|---|
| **I** | Inspección | Revisar archivos, configuración o el equipo, sin hacerlo funcionar | `cpcd.conf` a 921600 con RTS/CTS; firewall cargado antes que `hostapd` |
| **A** | Análisis | Cálculo, revisión de código o pruebas unitarias automáticas sobre funciones aisladas | El mensaje del punto mide ≤ 180 bytes en todos los casos |
| **D** | Demostración | Hacerlo funcionar y observar si pasa o no, sin medir | Un reporte del celular aparece en el panel |
| **P** | Prueba | Hacerlo funcionar **midiendo** contra un umbral | 6.º reporte en 10 min → 429; unión en ≤ 5 min |

Las pruebas unitarias automáticas se clasifican como **A** (análisis): verifican la lógica con entradas controladas, sin el hardware real.

#### 2.1.3 Estados

| Estado | Significado |
|---|---|
| ✅ Verificado | Se cumplió el criterio y hay evidencia con fecha |
| ⚠️ Parcial | Se cumplió una parte o con observaciones |
| 🔄 En progreso | Hay resultados, pero falta repetirlo en V2 o guardar la evidencia |
| ⏳ Planeado | Aún no se ejecuta |
| ❌ No cumple | Se ejecutó y falló (ver la sección 6, defectos) |


### 2.2 Requisitos

#### 2.2.1 Misión

| ID | Requisito | Origen |
|---|---|---|
| WL-MIS-01 | WILINK debe permitir que un ciudadano envíe un reporte de emergencia desde su celular hasta el centro de mando sin usar internet, la red celular ni infraestructura externa. | RNF-01, RF-04 |
| WL-MIS-02 | WILINK debe entregar al centro **cada** reporte que el punto acepta, una sola vez, aunque el enlace de radio sea intermitente. | RF-06, RF-07 |
| WL-MIS-03 | El centro debe permitir que Bomberos vea los reportes ordenados por prioridad y registre cuáles ya atendió. | RF-08 |
| WL-MIS-04 | Personas no expertas deben poder usar el sistema e instalarlo y restablecerlo siguiendo el manual. | RNF-03, RF-11, RF-12 |

#### 2.2.2 Sistema

| ID | Padre | Requisito | Origen |
|---|---|---|---|
| WL-SIS-01 | MIS-01 | El centro debe formar una red Wi-SUN FAN 1.1 (NA, plan 1, PHY 2) y autenticar con EAP-TLS a cada radio que se une. | RF-01 |
| WL-SIS-02 | MIS-01 | Un radio encendido con el centro listo debe quedar unido (EAPOL → DHCPv6 → RPL DAO) en ≤ 5 min. | RF-01, Doc. 1 §3.3 |
| WL-SIS-03 | MIS-01 | Un reporte del punto debe llegar al centro, sea directo o a través de repetidores. | RF-04 |
| WL-SIS-04 | MIS-02 | La red debe recuperarse sola cuando un nodo cae, sin intervenir los radios, en ≤ **TBD-1** min. | RNF-05 |
| WL-SIS-05 | MIS-01 | El centro debe arrancar solo al encender (cpcd → wsbrd → centro.py) y reiniciar un servicio que falle. | RNF-02 |
| WL-SIS-06 | MIS-01 | El punto debe arrancar solo al encender, sin cable de red: firewall → AP → DHCP → portal → gt-mesh. | RNF-02, tarea 2 |
| WL-SIS-07 | MIS-02 | Un reporte creado en el portal debe quedar confirmado por el centro (`synced`) en ≤ **TBD-2** s, con el enlace actual. | RF-06 |
| WL-SIS-08 | MIS-02 | El sistema debe recibir sin pérdidas una ráfaga de 20 reportes en 1 min. | RB-05 |
| WL-SIS-09 | MIS-04 | Una persona ajena al proyecto debe enviar un reporte desde su celular, sin ayuda, en ≤ **TBD-3** min. | RNF-03 |
| WL-SIS-10 | MIS-04 | El sistema debe tener un procedimiento de puesta en marcha (bring-up) documentado en el manual. | RF-11 |
| WL-SIS-11 | MIS-04 | Debe existir un mecanismo de restablecimiento de fábrica, protegido contra el uso accidental. | RF-12 |
| WL-SIS-12 | MIS-01 | El sistema debe medir o actuar sobre al menos una variable física. **TBD-4** | RF-13 |
| WL-SIS-13 | MIS-01 | El sistema debe medir su uso de memoria, CPU, periféricos y canal de red. | RF-14 |
| WL-SIS-14 | MIS-01 | Los equipos deben ir en una carcasa que no empeore la señal de radio en más de **TBD-5** dB. | RNF-07 |

#### 2.2.3 Subsistema centro de mando

| ID | Padre | Requisito | Origen |
|---|---|---|---|
| WL-CEN-01 | SIS-01 | El PC debe comunicarse con el radio del kit por un enlace CPC cifrado (ECDH) a 921600 baudios con RTS/CTS, por la ruta fija `/dev/serial/by-id/…`. | RF-02 |
| WL-CEN-02 | MIS-02 | El centro debe aceptar los dos formatos de reporte (`PUNTO\|turno\|Tn\|Cn\|sector\|nombre\|referencia\|detalle` y `tipo;punto;turno;ubicacion;nombre`) y guardar todo lo demás como mensaje libre. | RF-05, Doc. 3 |
| WL-CEN-03 | MIS-03 | El centro debe asignar a cada reporte nuevo un radicado `CR-NNNN` (o `AS-NNNN` si es «a salvo») y una prioridad según su tipo, subiéndola un nivel con C3/C4, sin pasar de 1. | RF-05 |
| WL-CEN-04 | MIS-02 | El centro debe responder `OK\|punto\|turno\|radicado` a cada reporte válido y `ERR\|punto\|turno\|motivo` a cada reporte inválido del que conozca punto y turno, a la dirección que lo envió. | RF-06, Doc. 3 |
| WL-CEN-05 | MIS-02 | El centro debe reconocer un reenvío (mismo punto, turno y contenido) y devolver el mismo radicado sin guardarlo otra vez. | RF-07 |
| WL-CEN-06 | MIS-02 | El centro debe avisar de los turnos faltantes de cada punto. | RF-07 |
| WL-CEN-07 | MIS-02 | Un mensaje mal formado, binario o de más de 256 bytes no debe detener el receptor. | RB-04 |
| WL-CEN-08 | MIS-03 | El panel debe mostrar los reportes por prioridad y permitir marcarlos como vistos, dejando historial. | RF-08 |
| WL-CEN-09 | MIS-03 | El panel debe mostrar solo los radios conectados en ese momento y su ruta. | RF-09 |
| WL-CEN-10 | MIS-03 | El panel debe funcionar sin internet desde otro equipo de la red local del centro. | RF-10 |
| WL-CEN-11 | MIS-03 | El panel debe mostrar como texto el contenido recibido, sin ejecutarlo. | RNF-04 |
| WL-CEN-12 | MIS-02 | Solo debe poder correr un receptor en el UDP 1234; un segundo debe terminar con un mensaje claro. | Defecto 15 |

#### 2.2.4 Subsistema punto de acceso (GT01 «LaNubia»)

| ID | Padre | Requisito | Origen |
|---|---|---|---|
| WL-PUN-01 | SIS-03 | La Pi debe manejar su radio por la consola UART3 (115200, sin control de flujo): leer el estado, abrir un socket UDP y enviar y leer datagramas. | RF-03 |
| WL-PUN-02 | MIS-02 | El punto debe codificar cada reporte en el formato del contrato (`PUNTO\|turno\|Tn\|Cn\|sector\|nombre\|referencia\|detalle`): ASCII, sin espacios ni separadores extra y en ≤ 180 bytes. | Doc. 3, restricción de 255 caracteres |
| WL-PUN-03 | MIS-03 | El punto debe asignar el código Tn según el organismo y la situación elegidos: Salud → T1, Inundación y rescates → T2, incendio y gas → T3, infraestructura → T4, Policía → T7, otro o desconocido → T6. | Tarea T7 |
| WL-PUN-04 | MIS-03 | El nombre de la situación elegida debe viajar al inicio del detalle (`Robo_en_curso:_…`) y no recortarse nunca; si el mensaje no cabe, se recorta la descripción. | Tarea T7 |
| WL-PUN-05 | MIS-02 | El punto debe reenviar **el mismo texto** hasta recibir `OK`, esperando 1, 2, 4, 8 y luego 10 min entre intentos, sin abandonar nunca el reporte. | RF-06, Doc. 3 |
| WL-PUN-06 | MIS-02 | El punto debe marcar el reporte como confirmado (`synced`, con su radicado) al leer `OK`, y como rechazado, sin reintentar, al leer `ERR`. Una respuesta solo cuenta si está al inicio de una línea y es de su propio punto. | RF-06, defecto 25 |
| WL-PUN-07 | MIS-02 | El portal debe aceptar hasta 5 reportes por celular cada 10 min y responder 429 con `Retry-After` a partir del 6.º; los rechazados por validación no cuentan. | Tarea 3 |
| WL-PUN-08 | MIS-04 | El portal debe rechazar con 422 un reporte con organismo o situación inexistentes, una descripción de menos de 5 caracteres o sin nombre. | Validación del portal |
| WL-PUN-09 | MIS-03 | El panel de la Pi debe bloquear el inicio de sesión tras 5 fallos en 15 min, por IP y por usuario + IP (un celular no bloquea al organismo en otro), y vencer las sesiones a las 12 h. | Tarea 4 |
| WL-PUN-10 | MIS-03 | Cada organismo debe ver solo sus reportes en el panel de la Pi, y la consulta pública no debe mostrar el nombre ni el contacto de quien reporta. | Privacidad |
| WL-PUN-11 | SIS-06 | Desde la Wi-Fi del punto solo deben responder DHCP, DNS, HTTP e ICMP, y el firewall debe cargarse antes que el AP (si falla, el AP no sube). | Tarea 5 |
| WL-PUN-12 | MIS-03 | `/api/health` debe informar el estado del radio, la cola pendiente y el número de clientes conectados al AP. | Tarea 6, defecto 29 |


### 2.3 Matriz de verificación

**Fase:** U = unitaria (sin hardware), S = subsistema, E = extremo a extremo, C = campo.
**Implementa / Prueba:** quién hizo la función y quién la verificó (deben ser personas distintas). *Pendiente de completar con el equipo.*
**Evidencia:** archivo en `Resultados_Pruebas/` con el formato `<ID>_<descripcion>.<ext>` (ver la guía, sección 0.1), o el resumen de campo de la Pi.

#### 2.3.1 Sistema y misión

| Req. | Método | Criterio de aceptación | Pruebas | Fase | Implementa | Prueba | Estado | Evidencia |
|---|---|---|---|---|---|---|---|---|
| WL-MIS-01 | D | Un reporte hecho desde un celular conectado a `RED-EMERGENCIA-GT01` aparece en el panel del centro con el PC sin internet | IT-06, IT-14 | E | | | ✅ 05-dic: NUBIA-000021 → CR-0022 | RESUMEN-campo-20261205 (T7, paso 4) |
| WL-MIS-02 | P | 100 % de los reportes aceptados por el punto quedan `synced` y el centro tiene un solo registro por reporte | IT-12, RB-01, RB-05 | E | | | 🔄 22 de 22 confirmados (CR-0001…0022), sin duplicados; falta RB-01 y RB-05 | RESUMEN-campo (tarea 1: 14 synced, sin duplicados) |
| WL-MIS-03 | D | Bomberos ve el reporte nuevo en «sin ver» con su prioridad y lo pasa a «visto» | IT-07 | E | | | ⏳ | |
| WL-MIS-04 | D | Se cumplen WL-SIS-09, SIS-10 y SIS-11 | ME-05, BU-01, FR-01 | C | | | ⏳ | |
| WL-SIS-01 | I | Registro de wsbrd: `Wi-SUN Border Router is ready`; cada radio pasa por EAPOL antes de recibir dirección | UT-SBC-04, IT-01 | S | | | ✅ 04-dic: BR listo y nodos autenticados | *subir `UT-SBC-04_wsbrd.log`* |
| WL-SIS-02 | P | Unión en ≤ 5 min, en 3 repeticiones | IT-01, ME-03 | S | | | 🔄 82–108 s (04-dic) y 60–140 s tras reiniciar el BR; falta la tabla de 3 repeticiones | `tiempo_union.py` |
| WL-SIS-03 | P | Directo: ping desde el centro con < 5 % de pérdida en 100 paquetes. Con repetidor: la ruta pasa por él (2 saltos) | IT-02, IT-04, IT-05 | S | | | ⚠️ Directo ✅ (d0df 0 %; d0de 5/5). Multisalto no logrado en V2: RPL prefiere el enlace directo (defecto 27) | §5.4 |
| WL-SIS-04 | P | Al apagar un repetidor o desconectar el USB del kit, los nodos vuelven solos en ≤ TBD-1 min | IT-05, IT-11 | S | | | ⚠️ 05-dic: tras reiniciar la Pi, el radio no volvió hasta reiniciar el BR (`frame cnt < cnt-min`). Ver defecto 33 | RESUMEN-campo (riesgos) |
| WL-SIS-05 | D | Tras reiniciar el PC con el kit conectado, el panel responde sin tocar nada | IT-10 | S | | | ⏳ (los servicios existen, pero no están habilitados al arranque a propósito) | |
| WL-SIS-06 | D | Tras reiniciar la Pi sin cable: firewall → `hostapd` → DHCP y portal accesible desde un celular | IT-13 | S | | | ✅ 05-dic 16:35: firewall 16:35:42 → hostapd 16:35:48 → AP 16:35:50 | RESUMEN-campo (tarea 2) |
| WL-SIS-07 | P | Tiempo desde «Enviar» en el portal hasta `synced` ≤ TBD-2 s en 10 de 10 reportes | IT-06, ME-02 | E | | | 🔄 1 medición: ~72 s (NUBIA-000007); el 05-dic los reportes se confirmaron al primer intento | §5.4 |
| WL-SIS-08 | P | 20 reportes en 1 min: 20 de 20 en el centro y sin avisos falsos de turnos faltantes | RB-05, ME-04 | E | | | 🔄 5 reportes seguidos confirmados al primer intento (CR-0015…0019, 05-dic); falta la ráfaga de 20 | RESUMEN-campo (tarea 3) |
| WL-SIS-09 | P | Lo logra sin ayuda en ≤ TBD-3 min | ME-05 | C | | | ⏳ | |
| WL-SIS-10 | D | Un equipo nuevo queda funcionando solo con el manual | BU-01 | C | | | ⏳ (manual de la Pi corregido: `MANUAL-wilink-corregido.md`) | |
| WL-SIS-11 | D | El restablecimiento lleva el equipo al estado de bring-up y no se activa por accidente | FR-01, FR-02, FR-03 | C | | | ⏳ (mecanismo por definir) | |
| WL-SIS-12 | P | TBD-4 | SE-01 | C | | | ⏳ | |
| WL-SIS-13 | P | Se registran memoria, CPU, puertos y bytes por interfaz de cpcd, wsbrd, centro.py y gt-mesh | IS-01…IS-04 | S | | | ⏳ | |
| WL-SIS-14 | P | Diferencia de RSSI caja cerrada / abierta ≤ TBD-5 dB y Pi ≤ 80 °C en 30 min | CA-01, CA-02 | C | | | ⏳ | |

#### 2.3.2 Centro de mando

| Req. | Método | Criterio de aceptación | Pruebas | Fase | Implementa | Prueba | Estado | Evidencia |
|---|---|---|---|---|---|---|---|---|
| WL-CEN-01 | I, D | `cpcd.conf` con 921600 y `hardflow true`; `Binding successful`; cpcd muestra la versión del radio sin errores de E/S | UT-SBC-01…03 | S | | | ✅ 04-dic | *subir los registros* |
| WL-CEN-02 | A, D | Pruebas automáticas en OK y `probar.py`: los 11 mensajes reciben lo esperado | UT-SW-07, UT-SW-01 | U, S | | | ✅ UT-SW-07 (05-dic). UT-SW-01: ✅ en V1, falta repetir | `UT-SW-07_unittest.log` |
| WL-CEN-03 | A | Radicados consecutivos `CR-0001…`, `AS-…` para «a salvo»; T7 → prioridad 2; C3/C4 suben un nivel; T1 + C4 queda en 1 | UT-SW-07, UT-SW-04 | U | | | ✅ 05-dic | `UT-SW-07_unittest.log` |
| WL-CEN-04 | A, D | `OK\|LANUBIA\|21\|CR-0022` vuelve a la IPv6 del radio del punto; `ERR` solo cuando hay punto y turno | UT-SW-07, IT-04, IT-06 | U, E | | | ✅ 05-dic (unitarias y CR-0021/0022 en campo) | `UT-SW-07_unittest.log`, RESUMEN-campo |
| WL-CEN-05 | A, P | Reenvío idéntico → mismo radicado y `recepciones` sube; mismo turno con otro contenido → reporte nuevo con aviso | UT-SW-07, UT-SW-02, IT-12 | U, E | | | ✅ Unitarias 05-dic; en campo: NUBIA-000005 llegó 2 veces → un solo CR-0004 (04-dic) | §5.4 |
| WL-CEN-06 | A | Turnos 6, 8 y 11 → aviso «faltan 7, 9, 10» | UT-SW-07, UT-SW-03 | U | | | ✅ 05-dic | `UT-SW-07_unittest.log` |
| WL-CEN-07 | A, P | Binario, `LANUBIA\|abc`, vacío y más de 256 bytes → `ERR` o mensaje libre; el receptor sigue | UT-SW-07, RB-04 | U, S | | | ✅ Unitarias 05-dic; RB-04 ⏳ | `UT-SW-07_unittest.log` |
| WL-CEN-08 | D | El reporte pasa de «Emergencias sin ver» a «Ya vistas» y queda una fila en `historial` | IT-07, UT-SW-07 | U, E | | | ⚠️ La lógica pasa; la primera nota queda con un salto de línea al inicio (defecto 32). IT-07 ⏳ | `UT-SW-07_unittest.log` |
| WL-CEN-09 | D | Solo aparecen los radios que responden al ping | IT-08 | E | | | ⏳ (✅ en V1) | |
| WL-CEN-10 | D | El panel abre desde un celular en la red local del centro con internet desconectado | IT-09 | E | | | ⏳ | |
| WL-CEN-11 | D | Con `<script>alert(1)</script>` en el detalle no aparece ninguna ventana y se ve el texto literal | UT-SW-05 | S | | | ⏳ (✅ en V1) | |
| WL-CEN-12 | D | El segundo `centro.py` termina con «El puerto UDP 1234 ya está en uso» | UT-SW-06 | S | | | ⏳ (✅ en V1) | |

#### 2.3.3 Punto de acceso

| Req. | Método | Criterio de aceptación | Pruebas | Fase | Implementa | Prueba | Estado | Evidencia |
|---|---|---|---|---|---|---|---|---|
| WL-PUN-01 | A, D | `[Socket created: N]` se interpreta como el socket N; `Operational (5)` y la IPv6 se leen bien; con `gt-mesh` activo el radio queda Operational y abre su socket | UT-PA-02, UT-SBC-05, UT-PT-01 | U, S | | | ✅ Unitarias 05-dic; socket 37 abierto al segundo tras reiniciar (05-dic 18:04); autoprueba 26/26 (04-dic) | `UT-PA_unittest.log`, RESUMEN-campo (T7 paso 3) |
| WL-PUN-02 | A | En todos los casos probados: 8 campos, sin espacios ni `;`, ASCII y ≤ 180 bytes; el centro lo acepta (prueba de contrato) | UT-PA-02, UT-PA-04 | U | | | ✅ 05-dic | `UT-PA_unittest.log` |
| WL-PUN-03 | A, D | Las 26 situaciones del portal dan el Tn de la tabla; Policía / «Robo en curso» llega al panel como «Seguridad / Policía» | UT-PA-01, UT-PA-04, IT-14 | U, E | | | ✅ 05-dic: unitarias y CR-0022 en el panel | `UT-PA_unittest.log`, RESUMEN-campo (T7 paso 4) |
| WL-PUN-04 | A | Con descripción, sector y nombre largos, el mensaje mide ≤ 180 bytes y conserva `Violencia_intrafamiliar:_` | UT-PA-02 | U | | | ✅ 05-dic (en la Pi: texto largo → 179 bytes con el nombre intacto) | `UT-PA_unittest.log` |
| WL-PUN-05 | A, P | Espera 1, 1, 2, 4, 8, 10, 10… min; con más intentos que el tope sigue en la cola; el texto guardado se reenvía igual aunque cambie la base | UT-PA-02, IT-12 | U, E | | | ✅ Unitarias 05-dic; en campo: 7 de 14 envíos con reintento, todos confirmados (04-dic) | §5.4 |
| WL-PUN-06 | A, P | `OK` → `synced` con radicado; `ERR` → `rejected` sin reintento; el eco del comando y las respuestas de otro punto no cuentan; un `ERR` tardío no deshace un `OK` | UT-PA-02, UT-PT-02 | U, S | | | ✅ Unitarias 05-dic. UT-PT-02 con el centro real ⏳ | `UT-PA_unittest.log` |
| WL-PUN-07 | A, P | 5 × 201 y luego 429 con `Retry-After`; otro celular sí puede enviar; 10 reportes inválidos no gastan cupo | UT-PA-03, SG-02 | U, C | | | ✅ 05-dic 16:59: 1–5 → 201, 6–7 → 429 de nginx, 8.º → 429 del backend; IP del celular separada (17:02) | RESUMEN-campo (tarea 3) |
| WL-PUN-08 | A | Los 6 casos inválidos → 422 | UT-PA-03 | U | | | ✅ 05-dic | `UT-PA_unittest.log` |
| WL-PUN-09 | A, P | 5 fallos → 401 y el 6.º → 429; la clave correcta entra desde otra IP; sesión de más de 12 h → 401; usuario inexistente responde igual | UT-PA-03, SG-03 | U, C | | | ✅ 05-dic (unitarias y en el panel desde el iPhone, 17:34) | RESUMEN-campo (tarea 4) |
| WL-PUN-10 | A | `/api/reports/{id}` no contiene `reporter_name` ni `contact`; Policía solo ve reportes de Policía | UT-PA-03 | U | | | ✅ 05-dic | `UT-PA_unittest.log` |
| WL-PUN-11 | I, P | `gt-firewall.service` tiene `Before=hostapd…`; desde un celular en el AP, SSH (22) y 111 no responden y el portal sí | SG-01 | C | | | ✅ 05-dic (tarea 5) | RESUMEN-campo (tarea 5) |
| WL-PUN-12 | D | `clients` = 0 sin celulares y 1 con un iPhone conectado | IT-15 | C | | | ✅ 05-dic 17:45 | RESUMEN-campo (tarea 6) |

#### 2.3.4 Pruebas nuevas que agrega esta versión

| ID | Qué se hace | Aprobada si |
|---|---|---|
| UT-PA-01 | `test_situaciones.py`: tabla organismo → situación → Tn | Todas en OK |
| UT-PA-02 | `test_mesh.py`: mensaje, respuestas, consola y cola de `gt-mesh` | Todas en OK |
| UT-PA-03 | `test_main.py`: API del portal (reportes, límites, login, sesiones, privacidad) | Todas en OK (necesita FastAPI y httpx) |
| UT-PA-04 | Prueba de contrato: cada mensaje que arma `mesh.py` lo acepta `formato.py` del centro, y la Pi reconoce el `OK` que devuelve | Todas en OK |
| IT-14 | Portal → Policía / «Robo en curso» → centro | El panel muestra «Seguridad / Policía» con el detalle `Robo_en_curso:…` |
| IT-15 | `curl http://192.168.50.1/api/health` sin y con un celular conectado | `ap.clients` cambia de 0 a 1 |
| SG-01 | Firewall antes que el AP; puertos desde un celular en `RED-EMERGENCIA-GT01` | Solo DHCP, DNS, HTTP e ICMP responden |
| SG-02 | Límite de reportes por celular | 6.º en 10 min → 429 |
| SG-03 | Límite de intentos de login y vencimiento de sesiones | 6.º fallo → 429; sesión > 12 h → 401 |


### 2.4 Pruebas unitarias automáticas

Usan solo la biblioteca estándar `unittest`, una **base temporal** (no tocan `reportes.db` ni `/opt/gt/data`) y ningún radio.

#### 2.4.1 Cómo se ejecutan

Centro (UT-SW-07), en el PC:
```bash
cd Codigo/Centro_PC && python3 -m unittest discover -s tests -v 2>&1 | tee ~/evidencias/UT-SW-07_unittest.log
```

Punto de acceso (UT-PA-01 a UT-PA-04), en el PC o en la Pi. Sin FastAPI, las 20 pruebas de `test_main.py` se saltan:
```bash
cd Codigo/Punto_Acceso_RPi4 && python3 -m unittest discover -s tests -v 2>&1 | tee ~/evidencias/UT-PA_unittest.log
```

Para correr también `test_main.py` en el PC (entorno temporal con las versiones de la Pi):
```bash
python3 -m venv /tmp/venv-gt && /tmp/venv-gt/bin/pip install -r Codigo/Punto_Acceso_RPi4/requirements.txt httpx
```
```bash
cd Codigo/Punto_Acceso_RPi4 && /tmp/venv-gt/bin/python -m unittest discover -s tests -v 2>&1 | tee ~/evidencias/UT-PA_unittest.log
```

#### 2.4.2 Qué cubre cada archivo

| Archivo | Pruebas | Requisitos | Qué verifica |
|---|---|---|---|
| `Centro_PC/tests/test_formato.py` | 27 | CEN-02, CEN-03, CEN-04, CEN-07 | Formatos `\|` y `;`, los 7 códigos T, el mensaje T7 real, campos opcionales y largos, prioridades, errores con y sin turno, binario, más de 256 bytes, respuestas `OK`/`ERR` |
| `Centro_PC/tests/test_almacen.py` | 15 | CEN-05, CEN-06, CEN-08 | Duplicados, turno repetido con aviso, «a salvo», huecos por punto, cambio de estado e historial, persistencia al reabrir. Incluye el defecto 32 como *fallo esperado* |
| `Centro_PC/tests/test_receptor.py` | 8 | CEN-04, CEN-05, CEN-06, CEN-07 | Respuesta a cada datagrama con un transporte falso, destino de la respuesta, reenvíos, `ERR`, texto libre, aviso de turno faltante |
| `Centro_PC/tests/test_centro.py` | 4 | CEN-08 | Estado que recibe el panel: los puntos `PRUEBA…` van aparte, no generan turnos faltantes ni cuentan como vistos |
| `Punto_Acceso_RPi4/tests/test_situaciones.py` | 8 | PUN-03 | Tabla organismo → Tn, Policía → T7, Inundación → T2, y que el centro conoce todos los códigos |
| `Punto_Acceso_RPi4/tests/test_mesh.py` | 31 | PUN-01, PUN-02, PUN-04, PUN-05, PUN-06 | Mensaje del contrato (incluido el de la prueba T7), recortes a 180 bytes, reenvío idéntico, `OK`/`ERR`, eco, sockets, estados de la cola, espera creciente, alternancia nuevo/reintento y prueba de contrato con el centro |
| `Punto_Acceso_RPi4/tests/test_main.py` | 20 | PUN-07, PUN-08, PUN-09, PUN-10, PUN-12 | API del portal: tipo según la situación, validaciones, límite de reportes, `RateWindow`, login, sesiones, privacidad y catálogo |

#### 2.4.3 Resultado de la ejecución (5 de diciembre de 2026, PC, Python 3.12.3)

| Conjunto | Resultado |
|---|---|
| Centro (`Centro_PC/tests`) | 54 pruebas: **53 OK** y 1 fallo esperado (defecto 32) |
| Punto, sin FastAPI | **39 OK**, 20 saltadas |
| Punto, con FastAPI 0.165.1 (entorno temporal) | **59 OK** |

> Falta correrlas en la Pi (Python 3.13.5) y guardar los `.log` en `Resultados_Pruebas/`.


### 2.5 Cobertura

| Grupo | Requisitos | ✅ | ⚠️ | 🔄 | ⏳ |
|---|---|---|---|---|---|
| Misión | 4 | 1 | 0 | 1 | 2 |
| Sistema | 14 | 2 | 2 | 3 | 7 |
| Centro | 12 | 7 | 1 | 0 | 4 |
| Punto de acceso | 12 | 12 | 0 | 0 | 0 |
| **Total** | **42** | **22** | **3** | **4** | **13** |

El punto de acceso es el subsistema más verificado gracias a las tareas de campo del 5 de diciembre. Lo más débil es el nivel de sistema: multisalto (SIS-03), recuperación sola (SIS-04), bring-up y factory reset (SIS-10, SIS-11), sensado (SIS-12) y carcasa (SIS-14).


### 2.6 Valores por definir (TBD)

| ID | Valor | Propuesta | Responsable |
|---|---|---|---|
| TBD-1 | Tiempo máximo de recuperación de la red (SIS-04) | 10 min (el doble de la unión observada) | Equipo |
| TBD-2 | Tiempo máximo hasta la confirmación (SIS-07) | 120 s (hoy ~72 s con enlace débil) | Equipo |
| TBD-3 | Tiempo máximo de uso por una persona ajena (SIS-09) | 3 min | Equipo |
| TBD-4 | Variable física que se mide o actúa (SIS-12) | Por definir (p. ej. voltaje de la batería de un repetidor) | Equipo |
| TBD-5 | Pérdida máxima de señal por la carcasa (SIS-14) | 3 dB | Equipo |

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
| 28 | **V2, punto** | **Abierto:** el reloj de la Pi va atrasado | La Pi no tiene RTC, y en modo AP no tiene NTP ni ruta IP a la malla | No afecta la entrega (el centro usa su hora). Propuesta: módulo RTC DS3231 |
| 29 | **V2, punto** | **Cerrado 05-dic:** el panel de la Pi mostraba "—" en clientes del AP | `main.py` consultaba `iw dev SoftAp0` y la interfaz es `wlan0` | `GT_AP_IFACE=wlan0` e `iw` con ruta completa (tarea 6) |
| 30 | **V2, punto** | **Cerrado en parte 05-dic:** contraseñas iniciales del panel de la Pi | Prototipo | Cambiadas en la Pi con `cambiar_claves.py` + límite de intentos (tarea 4). `main.py` conserva las de prueba para instalaciones nuevas. El Wi-Fi sigue abierto **por diseño** |
| 31 | **V2, punto** | **Abierto:** con la cola vacía, `gt-mesh` cierra y abre su socket cada ~2 min | `GT_MESH_REOPEN_AFTER=25` ciclos | Inofensivo, pero llena el registro |
| 32 | **V2, centro** | **Abierto:** la primera nota de un reporte empieza con un salto de línea | `TRIM()` de SQLite solo quita espacios | En `almacen.cambiar_estado`: `TRIM(notas \|\| char(10) \|\| ?, char(10))`. Lo detecta `test_almacen.py` |
| 33 | **V2** | **Abierto:** tras reiniciar la Pi, su radio no vuelve hasta reiniciar el router de borde | El BR descarta las tramas: `drop 15.4: frame cnt < cnt-min` | Mitigación: reiniciar `wisun-borderrouter`. Visto una vez (05-dic 16:35) |
| 34 | **V2, centro** | **Abierto:** el kit se desconecta del USB y el BR queda apagado hasta arrancarlo a mano | USB del kit (defecto 18) | Visto 04-dic 15:05 y 05-dic 14:55 y 18:38. Proponer reinicio automático al reconectar |
| 35 | **V2, punto** | **Abierto:** el portal dice «Reporte enviado a Policía Nacional», pero todo va a un único centro | No hay ruteo por organismo | Cambiar el texto o implementar el ruteo (aplazado) |
| 36 | **V2** | **Abierto:** la prioridad que elige el ciudadano no viaja al centro | El contrato no tiene ese campo | Decidir si se agrega al contrato |
