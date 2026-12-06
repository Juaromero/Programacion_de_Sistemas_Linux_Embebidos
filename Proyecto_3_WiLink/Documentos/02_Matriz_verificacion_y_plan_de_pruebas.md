# Documento 2 — Matriz de verificación y plan de pruebas

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026
Integrantes y roles: [Documento 4](04_Declaracion_participacion.md) · Requisitos: [Documento 1, sección 3](01_Especificacion_tecnica_y_arquitectura.md#3-requerimientos-y-restricciones)

**Contenido:** [1. Estrategia](#1-estrategia-de-verificación) · [2. Matriz](#2-matriz-de-verificación) · [3. Plan de pruebas](#3-plan-de-pruebas) · [4. Resultados](#4-resultados) · [5. Defectos](#5-defectos)

---

## 1. Estrategia de verificación

Se verifica la **arquitectura V2**: kit FG25-PK6011A + PC con Linux en el centro de mando, y Raspberry Pi 4 + radio WS8858FLS en el punto de acceso GT01 «LaNubia». Cada requisito del Documento 1 tiene un criterio de aceptación medible y al menos una prueba. Las pruebas avanzan por niveles y no se pasa al siguiente sin aprobar el anterior:

| Nivel | Qué se prueba | Pruebas |
|---|---|---|
| U — Unitario | Lógica del software, sin radios (pruebas automáticas) | UT-SW, UT-PA, UT-PT |
| S — Subsistema | Cada radio, el enlace computador ↔ microcontrolador y la red Wi-SUN | UT-RF, UT-SBC, IT-01 a IT-05, IT-10, IT-11, IT-13 |
| E — Extremo a extremo | Celular → portal → malla → centro → confirmación → panel | IT-06 a IT-09, IT-12, IT-14, RB |
| C — Campo y producto | Seguridad del punto, bring-up, factory reset, sensado, instrumentación, mediciones y carcasa | SG, BU, FR, SE, IS, ME, CA |

| Método | Significado |
|---|---|
| **I** — Inspección | Se revisa la configuración, el código o el equipo sin hacerlo funcionar |
| **A** — Análisis | Pruebas unitarias automáticas o cálculo |
| **D** — Demostración | Se hace funcionar y se observa si pasa o no |
| **P** — Prueba | Se hace funcionar midiendo contra un umbral |

**Estados:** ✅ verificado · ⚠️ parcial · 🔄 en progreso (hay datos, falta completar) · ⏳ por ejecutar · ❌ no cumple.
**Responsables:** quien implementó la función / quien la probó (deben ser personas distintas). *Pendiente de completar con el equipo.*

---

## 2. Matriz de verificación

| Grupo | Requisitos | ✅ | ⚠️ | 🔄 | ⏳ | ❌ |
|---|---|---|---|---|---|---|
| Misión | 4 | 1 | 0 | 1 | 2 | 0 |
| Sistema | 14 | 2 | 2 | 3 | 7 | 0 |
| Centro de mando | 13 | 8 | 1 | 0 | 4 | 0 |
| Punto de acceso | 12 | 11 | 0 | 0 | 0 | 1 |
| **Total** | **43** | **22** | **3** | **4** | **13** | **1** |

En el punto de acceso solo falla la privacidad de la API (WL-PUN-10, defecto 37). Lo pendiente se concentra en el nivel de sistema: multisalto, recuperación sola de la red, bring-up, factory reset, sensado, instrumentación y carcasa.

### 2.1 Misión

| Requisito | Criterio de aceptación | Mét. | Pruebas | Responsables | Estado |
|---|---|---|---|---|---|
| **WL-MIS-01** Reporte sin internet | Un reporte hecho desde un celular en `RED-EMERGENCIA-GT01` aparece en el panel del centro con el PC sin internet | D | IT-06, IT-14 | — / — | ✅ 05-dic |
| **WL-MIS-02** Cada reporte, una vez | 100 % de los reportes aceptados por el punto quedan confirmados y el centro guarda uno por reporte | P | IT-12, RB-01, RB-05, RB-06 | — / — | 🔄 Faltan RB |
| **WL-MIS-03** Atención por prioridad | Bomberos ve el reporte nuevo en «sin ver» con su prioridad y lo pasa a «visto» | D | IT-07 | — / — | ⏳ |
| **WL-MIS-04** Uso por no expertos | Se cumplen SIS-09, SIS-10 y SIS-11 | D | ME-05, BU-01, FR-01 | — / — | ⏳ |

### 2.2 Sistema

| Requisito | Criterio de aceptación | Mét. | Pruebas | Responsables | Estado |
|---|---|---|---|---|---|
| **WL-SIS-01** Red y autenticación | `Wi-SUN Border Router is ready`; cada radio pasa por EAPOL antes de recibir dirección | I | UT-RF-01, UT-RF-02, UT-SBC-04, IT-01 | — / — | ✅ 04-dic |
| **WL-SIS-02** Unión ≤ 5 min | Unión en ≤ 5 min en 3 repeticiones | P | IT-01, ME-03 | — / — | 🔄 1 de 3 |
| **WL-SIS-03** Directo o multisalto | Directo: < 5 % de pérdida en 100 pings. Multisalto: la ruta pasa por el repetidor | P | IT-02 a IT-05, ME-01 | — / — | ⚠️ Solo directo |
| **WL-SIS-04** Recuperación sola | Los nodos vuelven solos en ≤ TBD-1 min tras apagar un repetidor o desconectar el kit | P | IT-05, IT-11, ME-03 | — / — | ⚠️ Defecto 33 |
| **WL-SIS-05** Arranque del centro | Tras reiniciar el PC con el kit conectado, el panel responde sin intervención | D | IT-10 | — / — | ⏳ |
| **WL-SIS-06** Arranque del punto | Tras reiniciar la Pi sin cable: firewall → AP → DHCP, y el portal abre en un celular | D | IT-13 | — / — | ✅ 05-dic |
| **WL-SIS-07** Confirmación ≤ TBD-2 | De «Enviar» a confirmado en ≤ TBD-2 s, en 10 de 10 reportes | P | IT-06, ME-02 | — / — | 🔄 1 medición |
| **WL-SIS-08** Ráfaga de 20 | 20 de 20 reportes en el centro, sin avisos falsos de turnos faltantes | P | RB-05, ME-04 | — / — | 🔄 5 de 20 |
| **WL-SIS-09** Uso sin ayuda | Una persona ajena envía un reporte sola en ≤ TBD-3 min | P | ME-05 | — / — | ⏳ |
| **WL-SIS-10** Bring-up | Un equipo nuevo queda funcionando solo con el manual | D | BU-01 | — / — | ⏳ |
| **WL-SIS-11** Factory reset | Vuelve al estado de bring-up y no se activa por accidente | D | FR-01 a FR-03 | — / — | ⏳ |
| **WL-SIS-12** Sensado o actuación | TBD-4 | P | SE-01 | — / — | ⏳ |
| **WL-SIS-13** Instrumentación | Se registran memoria, CPU, puertos y bytes por interfaz de cpcd, wsbrd, centro.py y gt-mesh | P | IS-01 a IS-04, RB-06 | — / — | ⏳ |
| **WL-SIS-14** Carcasa | RSSI con la caja cerrada ≤ TBD-5 dB peor que abierta; Pi ≤ 80 °C en 30 min | P | CA-01, CA-02 | — / — | ⏳ |

### 2.3 Centro de mando

| Requisito | Criterio de aceptación | Mét. | Pruebas | Responsables | Estado |
|---|---|---|---|---|---|
| **WL-CEN-01** Enlace CPC cifrado | `cpcd.conf` a 921600 con `hardflow true`; `Binding successful`; sin errores de E/S | I, D | UT-SBC-01 a UT-SBC-03 | — / — | ✅ 04-dic |
| **WL-CEN-02** Formatos aceptados | Pruebas automáticas en OK; los 11 mensajes de `probar.py` reciben la respuesta esperada | A, D | UT-SW-07, UT-SW-01 | — / — | ✅ 05-dic |
| **WL-CEN-03** Radicado y prioridad | `CR-0001…` consecutivos, `AS-…` para «a salvo»; T7 → prioridad 2; C3/C4 suben un nivel sin pasar de 1 | A | UT-SW-07, UT-SW-04 | — / — | ✅ 05-dic |
| **WL-CEN-04** Respuesta OK / ERR | `OK\|LANUBIA\|21\|CR-0022` vuelve a la IPv6 del radio del punto; `ERR` solo con punto y turno | A, D | UT-SW-07, IT-04, IT-06 | — / — | ✅ 05-dic |
| **WL-CEN-05** Reenvíos | Reenvío idéntico → mismo radicado; mismo turno con otro contenido → reporte nuevo con aviso | A, P | UT-SW-07, UT-SW-02, IT-12 | — / — | ✅ 05-dic |
| **WL-CEN-06** Turnos faltantes | Turnos 6, 8 y 11 → aviso «faltan 7, 9, 10» | A | UT-SW-07, UT-SW-03 | — / — | ✅ 05-dic |
| **WL-CEN-07** Mensajes inválidos | Binario, `LANUBIA\|abc`, vacío o > 256 bytes → `ERR` o mensaje libre, y el receptor sigue | A, P | UT-SW-07, RB-03, RB-04 | — / — | ✅ 05-dic |
| **WL-CEN-08** Panel: visto e historial | El reporte pasa a «Ya vistas» y queda una fila en `historial` | A, D | UT-SW-07, IT-07 | — / — | ⚠️ Defecto 32 |
| **WL-CEN-09** Radios en línea | Solo aparecen los radios que responden al ping | D | IT-08 | — / — | ⏳ |
| **WL-CEN-10** Panel sin internet | El panel abre desde un celular de la red local del centro sin internet | D | IT-09 | — / — | ⏳ |
| **WL-CEN-11** Texto sin ejecutar | Con `<script>alert(1)</script>` en el detalle se ve el texto literal y no se abre ninguna ventana | D | UT-SW-05 | — / — | ⏳ |
| **WL-CEN-12** Un solo receptor | El segundo `centro.py` termina con «El puerto UDP 1234 ya está en uso» | D | UT-SW-06 | — / — | ⏳ |
| **WL-CEN-13** Sin dependencias | `Centro_PC` solo importa módulos de la biblioteca estándar de Python y sus propios archivos | I | — | — / — | ✅ 06-dic |

### 2.4 Punto de acceso

| Requisito | Criterio de aceptación | Mét. | Pruebas | Responsables | Estado |
|---|---|---|---|---|---|
| **WL-PUN-01** Consola del radio | Lee `Operational (5)`, la IPv6 y `[Socket created: N]`; con `gt-mesh` activo abre su socket | A, D | UT-PA-02, UT-RF-03, UT-SBC-05, UT-PT-01, RB-02 | — / — | ✅ 05-dic |
| **WL-PUN-02** Formato del contrato | 8 campos, ASCII, sin espacios ni `;`, ≤ 180 bytes, y el centro lo acepta | A | UT-PA-02, UT-PA-04, RB-03 | — / — | ✅ 05-dic |
| **WL-PUN-03** Código Tn | Las 26 situaciones del portal dan su Tn; Policía llega al panel como «Seguridad / Policía» | A, D | UT-PA-01, UT-PA-04, IT-14 | — / — | ✅ 05-dic |
| **WL-PUN-04** Situación en el detalle | Con textos largos el mensaje mide ≤ 180 bytes y conserva el nombre de la situación | A | UT-PA-02 | — / — | ✅ 05-dic |
| **WL-PUN-05** Reenvío sin abandono | Esperas de 1, 1, 2, 4, 8, 10… min; el reporte sigue en cola tras el tope; el texto se reenvía idéntico | A, P | UT-PA-02, IT-12 | — / — | ✅ 05-dic |
| **WL-PUN-06** OK / ERR en el punto | `OK` → confirmado con radicado; `ERR` → rechazado sin reintento; el eco y otros puntos no cuentan | A, P | UT-PA-02, UT-PT-02 | — / — | ✅ 05-dic |
| **WL-PUN-07** Límite de reportes | 5 × 201 y luego 429 con `Retry-After`; otro celular sí puede enviar | A, P | UT-PA-03, SG-02 | — / — | ✅ 05-dic |
| **WL-PUN-08** Validación | Los 6 casos inválidos → 422 | A | UT-PA-03 | — / — | ✅ 05-dic |
| **WL-PUN-09** Inicio de sesión | 6.º fallo → 429; la clave correcta entra desde otra IP; sesión > 12 h → 401 | A, P | UT-PA-03, SG-03 | — / — | ✅ 05-dic |
| **WL-PUN-10** Privacidad | Sin sesión, `/api/reports/public` no existe y `/api/reports/{id}` solo da el estado de entrega; Policía solo ve sus reportes y sus estadísticas | A, P | UT-PA-03, SG-04 | — / — | ❌ Defecto 37 |
| **WL-PUN-11** Firewall | El firewall carga antes que `hostapd`; desde el AP, SSH (22) y 111 no responden y el portal sí | I, P | SG-01 | — / — | ✅ 05-dic |
| **WL-PUN-12** Estado del punto | `/api/health` muestra 0 clientes sin celulares y 1 con un celular conectado | D | IT-15 | — / — | ✅ 05-dic |

---

## 3. Plan de pruebas

Cada prueba tiene un identificador, un objetivo y un criterio de aprobación. Los resultados están en la [sección 4](#4-resultados), y la evidencia (registros, capturas y tablas) se guarda en [`Resultados_Pruebas/`](Resultados_Pruebas/) con el nombre `<ID>_<descripcion>`. El procedimiento paso a paso de cada prueba, para el equipo, está en la [guía de ejecución](Guia_ejecucion_pruebas.md).

### 3.1 Pruebas unitarias

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| UT-RF-01 | Grabar y verificar el firmware RCP en el kit del centro | `commander verify` sin errores en el radio …2361 | SIS-01 |
| UT-RF-02 | Grabar y verificar `nodo_socket` en los radios d0de, d0df y d117 | `commander verify` sin errores en el radio correcto | SIS-01 |
| UT-RF-03 | Consola de un radio a 115200 | `wisun get wisun` → `Operational (5)` | PUN-01 |
| UT-SBC-01 | El PC reconoce el kit | Aparece su ruta en `/dev/serial/by-id/` | CEN-01 |
| UT-SBC-02 | cpcd se comunica con el radio | Muestra la versión del radio, sin errores de E/S | CEN-01 |
| UT-SBC-03 | Vinculación cifrada ECDH | `Binding successful` | CEN-01 |
| UT-SBC-04 | Router de borde listo | `Wi-SUN Border Router is ready` y `tun0` con la dirección del centro | SIS-01 |
| UT-SBC-05 | La Pi se comunica con su radio por UART3 | `[Socket created: N]`, `socket_write` y respuesta del radio | PUN-01 |
| UT-PT-01 | Autoprueba de `mesh.py` con simulador del radio y del centro | Todas las comprobaciones en OK | PUN-01, PUN-05, PUN-06 |
| UT-PT-02 | El punto respeta un `ERR` del centro real | Reporte `rechazado` con su motivo y sin reintentos | PUN-06 |
| UT-SW-01 | Formatos completo, corto y libre (`probar.py`) | Cada mensaje recibe `OK`, `ERR` o ninguna respuesta, según lo esperado | CEN-02 |
| UT-SW-02 | Duplicados | Reenvío idéntico → mismo radicado; otro contenido → nuevo con aviso | CEN-05 |
| UT-SW-03 | Turnos faltantes | Al pasar de 6 a 8 avisa que falta el 7 | CEN-06 |
| UT-SW-04 | Prioridad por cantidad de personas | C3 y C4 suben un nivel | CEN-03 |
| UT-SW-05 | El panel no ejecuta lo recibido | El `<script>` se ve como texto | CEN-11 |
| UT-SW-06 | Un solo receptor | El segundo `centro.py` termina con un mensaje claro | CEN-12 |
| UT-SW-07 | Pruebas automáticas del centro (`Codigo/Centro_PC/tests`) | Todas en OK (los fallos esperados documentan defectos abiertos) | CEN-02 a CEN-08 |
| UT-PA-01 | Tabla organismo → situación → Tn (`test_situaciones.py`) | Todas en OK | PUN-03 |
| UT-PA-02 | Mensaje, respuestas, consola y cola de `gt-mesh` (`test_mesh.py`) | Todas en OK | PUN-01, PUN-02, PUN-04 a PUN-06 |
| UT-PA-03 | API del portal: reportes, límites, sesiones y privacidad (`test_main.py`) | Todas en OK | PUN-07 a PUN-10, PUN-12 |
| UT-PA-04 | Contrato punto ↔ centro: el centro acepta cada mensaje del punto y el punto reconoce el `OK` | Todas en OK | PUN-02, PUN-03 |

### 3.2 Pruebas de integración

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| IT-01 | Unión de un radio | EAPOL, DHCP y DAO en el registro de wsbrd; aparece en `wisun_nodos.py` en ≤ 5 min | SIS-01, SIS-02 |
| IT-02 | Ping del centro a cada radio (100 paquetes) | Pérdida < 5 % | SIS-03 |
| IT-03 | UDP centro → radio (eco en el puerto 1234) | El radio devuelve el mismo texto | SIS-03 |
| IT-04 | UDP radio → centro con un reporte | El centro lo radica y responde `OK` | SIS-03, CEN-04 |
| IT-05 | Multisalto y recuperación | Ruta por el repetidor (2 saltos); al apagarlo, el punto busca otra ruta | SIS-03, SIS-04 |
| IT-06 | Celular → portal → malla → centro → confirmación | El reporte queda confirmado en la Pi y aparece en el panel | MIS-01, SIS-07, CEN-04 |
| IT-07 | Marcar un reporte como visto | Pasa a «Ya vistas» y queda `nuevo → visto` en el historial | MIS-03, CEN-08 |
| IT-08 | Radios en línea en el panel | Un radio apagado sale de la lista en unos 2 min | CEN-09 |
| IT-09 | Panel desde otro equipo, sin internet | El panel se usa desde un celular de la red local | CEN-10 |
| IT-10 | Arranque autónomo del centro | cpcd → wsbrd → centro suben solos, y un servicio detenido a la fuerza se reinicia | SIS-05 |
| IT-11 | Desconexión del USB del kit | Al reconectarlo, los radios vuelven a unirse sin tocarlos | SIS-04 |
| IT-12 | Reintentos con enlace débil | Todos los reportes se confirman y ninguno se guarda dos veces | MIS-02, CEN-05, PUN-05 |
| IT-13 | Arranque autónomo del punto | Tras reiniciar la Pi, el AP y el portal vuelven solos, con el firewall primero | SIS-06 |
| IT-14 | Policía / «Robo en curso» de extremo a extremo | El panel muestra «Seguridad / Policía» con el detalle `Robo_en_curso:…` | MIS-01, PUN-03 |
| IT-15 | Clientes del AP en `/api/health` | `clients` cambia de 0 a 1 al conectar un celular | PUN-12 |

### 3.3 Seguridad del punto de acceso

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| SG-01 | Firewall de la Wi-Fi abierta | Desde un celular solo responden DHCP, DNS, HTTP e ICMP; el firewall carga antes que el AP | PUN-11 |
| SG-02 | Límite de reportes por celular | El 6.º reporte en 10 min recibe 429 | PUN-07 |
| SG-03 | Intentos de inicio de sesión y sesiones | El 6.º fallo recibe 429; una sesión de más de 12 h recibe 401 | PUN-09 |
| SG-04 | Privacidad de la API sin iniciar sesión | `/api/reports/public` → 404; `/api/reports/{id}` solo devuelve `id`, `delivery` y `recibido`; `/api/stats` de un organismo cuenta solo sus reportes | PUN-10 |

### 3.4 Robustez

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| RB-01 | Corte del centro con 3 reportes en cola en el punto | Al volver llegan los 3, sin duplicados | MIS-02 |
| RB-02 | Reinicio del radio del punto | `gt-mesh` reabre el socket y el siguiente reporte llega | PUN-01 |
| RB-03 | Reporte con un detalle de 120 caracteres | Se recorta de forma predecible y el centro no falla | CEN-07, PUN-02 |
| RB-04 | Mensajes mal formados (`LANUBIA\|abc`, vacío, binario) | `ERR` o mensaje libre, sin caídas | CEN-07 |
| RB-05 | Ráfaga de 20 reportes en 1 min | Llegan los 20, sin avisos falsos de turnos faltantes | MIS-02, SIS-08 |
| RB-06 | Una hora con un reporte por minuto | 60 de 60 y memoria estable | MIS-02, SIS-13 |

### 3.5 Producto: bring-up, factory reset y sensado

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| BU-01 | Puesta en marcha siguiendo el manual, por un integrante que no la implementó | El centro queda funcionando sin ayuda | SIS-10 |
| FR-01 | Restablecimiento de fábrica | Se borra lo configurado en la puesta en marcha y el equipo la pide de nuevo | SIS-11 |
| FR-02 | Puesta en marcha después del restablecimiento | Igual que BU-01 | SIS-11 |
| FR-03 | Protección contra un restablecimiento accidental | Una pulsación corta (o el comando sin confirmar) no borra nada | SIS-11 |
| SE-01 | Sensado o actuación de la variable física | Error dentro de la tolerancia frente a un instrumento de referencia, o el actuador responde siempre | SIS-12 |

### 3.6 Instrumentación por software

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| IS-01 | Memoria y CPU de cpcd, wsbrd y centro.py, en reposo y con carga | Se obtienen promedio y máximo, y la memoria no crece sin parar | SIS-13 |
| IS-02 | Uso del canal (`tun0`) y puertos en uso | Los bytes por reporte cuadran con lo enviado; se ven UDP 1234 y TCP 8080 | SIS-13 |
| IS-03 | Acceso a los puertos serie (kit en el PC y UART3 en la Pi) | Se ven las lecturas y escrituras cuando pasa un reporte | SIS-13 |
| IS-04 | Fugas de memoria en cpcd | `definitely lost` = 0 bytes, o explicado | SIS-13 |

### 3.7 Mediciones y carcasa

| ID | Objetivo | Aprobada si | Requisitos |
|---|---|---|---|
| ME-01 | Señal y pérdida según la distancia, con y sin línea de vista | Tabla `distancia, RSSI, pérdida, latencia` hasta perder el radio | SIS-03 |
| ME-02 | Latencia a 1 y 2 saltos (100 pings cada una) | Tabla con promedio y máximo | SIS-07 |
| ME-03 | Tiempo de unión y de recuperación (3 repeticiones) | Tabla con promedio y máximo | SIS-02, SIS-04 |
| ME-04 | Capacidad: 10, 20, 40 y 80 reportes por minuto | Mayor tasa sin pérdidas | SIS-08 |
| ME-05 | Una persona ajena envía un reporte sin explicaciones | Lo logra sola; se anota el tiempo | SIS-09 |
| CA-01 | Inspección de la carcasa | Equipos fijos; antena y conectores accesibles; Pi ≤ 80 °C en 30 min | SIS-14 |
| CA-02 | La red con la caja cerrada | Pérdida y RSSI parecidos a los de la caja abierta | SIS-14 |

---

## 4. Resultados

### 4.1 Resumen por fecha

| Fecha | Versión | Pruebas | Resultado | Evidencia |
|---|---|---|---|---|
| 19-nov | PC + módulo RCP | Primer enlace | Ping a un radio: ~190 ms, 0 % de pérdida | — |
| 20 y 21-nov | V1 (Pi 5 + HAT) | Red, multisalto, portal → centro | Funcionando; antecedente ([4.6](#46-antecedente-v1-raspberry-pi-5--hat)) | — |
| 04-dic | V2, centro | UT-SBC-02 a 04, IT-02 | Router de borde listo; ping al repetidor d0df 323–365 ms, 0 % | *Por subir* |
| 04-dic | V2, punto → centro | UT-SBC-05, UT-PT-01, IT-04, IT-06, IT-12, IT-05 | 7 de 7 reportes con radicado; autoprueba 26/26; multisalto parcial ([4.2](#42-punto--centro-4-de-diciembre)) | [Resumen 04-dic](../Codigo/Punto_Acceso_RPi4/docs/RESUMEN-centro-v2-20261204.md) |
| 05-dic | V2, punto en campo | IT-13, SG-01 a 03, IT-14, IT-15 | Todo aprobado; reportes confirmados hasta CR-0022 ([4.3](#43-punto-de-acceso-en-campo-5-de-diciembre)) | [Resumen de campo 05-dic](../Codigo/Punto_Acceso_RPi4/RESUMEN-campo-20261205.md) |
| 05 y 06-dic | Software | UT-SW-07, UT-PA-01 a 04 | Centro 53 OK + 1 fallo esperado; punto 59 OK ([4.4](#44-pruebas-automáticas)) | [`UT-SW-07_unittest.log`](Resultados_Pruebas/UT-SW-07_unittest.log), [`UT-PA_unittest.log`](Resultados_Pruebas/UT-PA_unittest.log) |
| 06-dic | Software, punto | SG-04 | 21/24: fallan las 3 comprobaciones de privacidad (defecto 37) | [`SG-04_probar_organismos.log`](Resultados_Pruebas/SG-04_probar_organismos.log) |

> En [`Resultados_Pruebas/`](Resultados_Pruebas/) están los registros de las pruebas automáticas y de SG-04 (6-dic). Faltan los registros de consola de las pruebas con radios y de campo.

### 4.2 Punto → centro (4 de diciembre)

Montaje: Pi 4 con el radio d0de, repetidor d0df y centro V2.

| Reporte | Situación | Radicado | Intentos (Pi) | Recepciones (centro) |
|---|---|---|---|---|
| NUBIA-000001 | T1 | CR-0005 | 2 | 1 |
| NUBIA-000002 | T2 | CR-0001 | 1 | 1 |
| NUBIA-000003 | T2 | CR-0002 | 1 | 1 |
| NUBIA-000004 | T1 | CR-0003 | 1 | 1 |
| NUBIA-000005 | T4 | CR-0004 | 2 | **2** |
| NUBIA-000006 | T6 | CR-0006 | 4 | 1 |
| **NUBIA-000007** (desde un celular) | T2 | **CR-0007** | 2 | 1 |

- **Sin duplicados:** NUBIA-000005 llegó 2 veces y el centro devolvió el mismo CR-0004.
- **Reintentos:** 7 de 14 envíos necesitaron reintento; todos los reportes se recuperaron. El enlace directo estaba en −93 dBm.
- **Desde el celular:** NUBIA-000007 quedó confirmado unos 72 s después de crearse.
- **Multisalto (IT-05, parcial):** con d0df cerca del punto, este volvió a elegir el enlace directo con el centro: para RPL sale más barato que el camino de 2 saltos (defecto 27).

### 4.3 Punto de acceso en campo (5 de diciembre)

| Prueba | Resultado |
|---|---|
| IT-13 — Arranque autónomo | Reinicio sin cable a las 16:35: firewall 16:35:42 → `hostapd` 16:35:48 → AP 16:35:50; portal accesible desde un iPhone |
| SG-01 — Firewall | Desde el iPhone en el AP, el portal abre; SSH (22) y 111 no responden |
| SG-02 — Límite de reportes | Envíos 1–5 → 201; 6.º y 7.º → 429 de nginx; 8.º → 429 del backend. Otro celular sí envía. Los 5 confirmados al primer intento (CR-0015 a 0019) |
| SG-03 — Inicio de sesión | 5 fallos → 401 y el 6.º → 429; la clave vieja falla y la nueva entra desde el iPhone |
| IT-15 — Clientes del AP | `clients` = 0 sin celulares y 1 con el iPhone |
| IT-14 — Policía (T7) | Prueba manual `OK\|LANUBIA\|901\|CR-0021`; desde el portal, NUBIA-000021 → **CR-0022**, mostrado como «Seguridad / Policía» |
| Entrega | Todos los reportes del punto confirmados (radicados hasta CR-0022; CR-0021 fue la prueba manual), ninguno duplicado ni atascado |

### 4.4 Pruebas automáticas

Ejecutadas en el PC con Python 3.12.3, sin radios y con bases temporales.

| Archivo | Pruebas | Resultado |
|---|---|---|
| `Centro_PC/tests/test_formato.py` | 27 | OK |
| `Centro_PC/tests/test_almacen.py` | 15 | 14 OK + 1 fallo esperado (defecto 32) |
| `Centro_PC/tests/test_receptor.py` | 8 | OK |
| `Centro_PC/tests/test_centro.py` | 4 | OK |
| `Punto_Acceso_RPi4/tests/test_situaciones.py` | 8 | OK |
| `Punto_Acceso_RPi4/tests/test_mesh.py` | 31 | OK |
| `Punto_Acceso_RPi4/tests/test_main.py` | 20 | OK (con FastAPI 0.165.1; sin FastAPI se saltan) |
| `Punto_Acceso_RPi4/pruebas/probar_organismos.py` (SG-04) | 24 | 21 OK; fallan las 3 de privacidad (defecto 37) |

Falta ejecutarlas en la Pi (Python 3.13.5).

### 4.5 Mediciones

| Medición | V1 (Pi 5 + HAT) | V2 (kit + PC) |
|---|---|---|
| Ping, 1 salto | 136–240 ms | d0df: 150–365 ms; punto d0de (−91/−96 dBm): ~2,3 s (0,1–5,7 s) |
| Ping, 2 saltos | ~477 ms | Por medir (el punto no tomó la ruta por d0df) |
| RSSI en el centro, con antena | −42 a −57 dBm | d0df: −17 dBm (al lado) y −67/−73 dBm (lejos); d0de: −91 a −96 dBm |
| Tiempo de unión | 2 a 5 min | 82–108 s; 60–140 s tras reiniciar el router de borde |
| Tiempo hasta la confirmación | — | ~72 s (NUBIA-000007) |
| Reportes confirmados | — | Todos los del punto (hasta CR-0022) |

**No medido todavía:** potencia de transmisión, alcance en metros, cobertura, capacidad y consumo de energía.

### 4.6 Antecedente: V1 (Raspberry Pi 5 + HAT)

Arquitectura del 20 al 25 de noviembre, que se dejó porque la Pi 5 no era del equipo. Con el mismo `wsbrd` y el mismo `centro.py`: los nodos se unieron, el primer reporte real llegó el 20-nov a las 23:35 (sus 13 repeticiones se reconocieron como duplicados), y el 21-nov un repetidor llegó al centro a 2 saltos y se recuperó a 1 salto al quitar el radio intermedio. Estas pruebas se repiten en V2.

---

## 5. Defectos

### 5.1 Abiertos

| # | Problema | Causa | Propuesta |
|---|---|---|---|
| 26 | Enlace punto → centro en −93 dBm, con pérdidas y latencias de hasta 5,7 s | Distancia u obstáculos | Mitigado con reintentos. Mejorar la antena o la ubicación, o que el punto use d0df |
| 27 | El punto no usa el repetidor d0df | RPL prefiere el enlace directo | Acercar d0df, probar `wisun mac_deny` sin `save`, o subir la sensibilidad mínima del radio |
| 28 | El reloj de la Pi se atrasa | Sin RTC, y en modo AP sin NTP ni ruta IP a la malla | Módulo RTC DS3231 |
| 30 | Contraseñas del panel de la Pi (cerrado en parte) | Prototipo | Ya cambiadas en la Pi (tarea 4). `main.py` conserva las de prueba para instalaciones nuevas. El Wi-Fi es abierto por diseño |
| 31 | Con la cola vacía, `gt-mesh` reabre su socket cada ~2 min | `GT_MESH_REOPEN_AFTER=25` | Inofensivo; solo llena el registro |
| 32 | La primera nota de un reporte en el centro empieza con un salto de línea | `TRIM()` de SQLite solo quita espacios | `TRIM(notas \|\| char(10) \|\| ?, char(10))` en `almacen.cambiar_estado`. Lo detecta `test_almacen.py` |
| 33 | Tras reiniciar la Pi, su radio no vuelve hasta reiniciar el router de borde | El router descarta sus tramas (`frame cnt < cnt-min`) | Reiniciar `wisun-borderrouter`. Visto una vez (05-dic) |
| 34 | El kit se desconecta del USB y el router de borde queda apagado | USB del kit (ver defecto 18) | Visto 04-dic y dos veces el 05-dic. Reinicio automático al reconectar |
| 35 | El portal dice «Reporte enviado a Policía Nacional», pero todo va a un único centro | No hay ruteo por organismo | Cambiar el texto o implementar el ruteo |
| 36 | La prioridad que elige el ciudadano no viaja al centro | El contrato no tiene ese campo | Decidir si se agrega al Documento 3 |
| 37 | Cualquier celular en la Wi-Fi abierta puede leer, sin iniciar sesión, el sector y la descripción de los reportes (`/api/reports/public` y `/api/reports/{id}`, con ID consecutivos), y `/api/stats` muestra a cada organismo los totales de todos | Rutas públicas del backend de la Pi | Plan en [`tarea-pi-privacidad-panel-2026-12-05.md`](../Codigo/Punto_Acceso_RPi4/docs/tarea-pi-privacidad-panel-2026-12-05.md) (hallazgos 8 a 10 del estado de la Pi). Sin confirmar si ya se aplicó en la Pi |

### 5.2 Corregidos

| # | Versión | Problema | Causa | Solución |
|---|---|---|---|---|
| 1 | PC | cpcd: `secondary seems unresponsive` | VCOM del kit a 115200 sin control de flujo | VCOM a 921600 con RTS/CTS |
| 2 | PC | La clave de vinculación no coincide | El radio tenía otra clave | Borrado total del radio + `--bind ecdh` |
| 3 | Todas | `RPL storage out-of-date` | Almacenamiento viejo de wsbrd | Arrancar una vez con `wsbrd -D` |
| 4 | Todas | Chip medio grabado, `DP read/write failed` | Un `commander rtt connect` bloqueaba el J-Link | Cerrar RTT + `commander device recover` |
| 5 | Pi 4 | CTS (pin 31) siempre en alto | Falla del lado de la Raspberry | La Pi 4 se usa en el punto, sin RTS/CTS |
| 6 | V1 | cpcd no respondía en `ttyAMA0` | La HAT usa GPIO12/13 (UART4) | `dtoverlay=uart4-pi5` → `/dev/ttyAMA4` |
| 7 | V1 | El firmware RCP no respondía en la HAT | Pines distintos (PB00/PB01, sin RTS/CTS) | Firmware `centro_rcp_hat.s37` |
| 8 | V1 | Error de compilación sin control de flujo | El driver CPC exige más de 2 buffers RX | `SL_CPC_RX_BUFFER_MAX_COUNT = 6` |
| 9 | V1 | Barrido de GPIO «sin conexión» | Prueba no concluyente | Nueva prueba controlada Pi ↔ SWD |
| 10 | V1 | cpcd: `Failed to open key file` | No existía `/root/.cpcd` | Crear la carpeta |
| 11 | V1 | Señal débil (−89 a −101 dBm) | HAT sin antena | Antena en el u.FL |
| 12 | Todas | Mensajes del punto cortados | Consola de 128 caracteres | `nodo_socket.s37` con consola de 256, grabado en d0de, d0df y d117 |
| 13 | Todas | Reportes del punto guardados como mensajes libres | El punto usa su propio formato | El centro acepta los dos formatos |
| 14 | Todas | El punto reenviaba cada ~35 s | El centro no respondía | El centro responde `OK\|…\|CR-…` |
| 15 | Todas | `Address already in use` | Otro `centro.py` corriendo | Mensaje claro al arrancar |
| 16 | Todas | La lista de radios mostraba radios apagados | wsbrd recuerda registros viejos | Ping a cada radio; solo se muestran los conectados |
| 17 | Todas | `neighbor not found` tras reiniciar wsbrd | El centro aún no oía a los radios | Esperar 2 a 5 min y no reiniciar seguido |
| 18 | V2 | cpcd termina con «I/O error» y los nodos no se unen | El kit se desconectaba del USB | Otro puerto USB y nada conectado a los pines del kit |
| 19 | V2 | Al reconectar, el kit aparece como `ttyACM1` | Linux reasigna el número | Ruta fija `/dev/serial/by-id/…` |
| 20 | PC | wsbrd no arranca | Faltaba `/var/lib/wsbrd` | Crearla con dueño `wisun:wisun` |
| 21 | V2, punto | El centro no respondía a la Pi | La Pi enviaba JSON | `mesh.py` envía el formato del Documento 3 |
| 22 | V2, punto | La Pi reenviaba aunque el centro respondía | Respuestas de más de 20 s | Espera de 40 s (`GT_MESH_ACK_WAIT=40`) |
| 23 | V2, punto | Sockets huérfanos en el radio | La Pi no llevaba la cuenta | `mesh-sockets.json`; al arrancar cierra solo los propios |
| 24 | V2, punto | El tipo B se convertía en T5 | En el centro `B` es «a salvo» | B o desconocido → T6 |
| 25 | V2, punto | Respuestas sin detectar | Se descartaba lo que llegaba entre comandos | Se lee todo; `OK`/`ERR` solo cuentan al inicio de una línea |
| 29 | V2, punto | El panel de la Pi no mostraba los clientes del AP | Consultaba `SoftAp0`, no `wlan0` | `GT_AP_IFACE=wlan0` (tarea 6) |
