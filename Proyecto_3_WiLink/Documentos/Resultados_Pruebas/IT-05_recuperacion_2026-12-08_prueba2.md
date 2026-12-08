# IT-05 / WL-SIS-04 — Recuperación, prueba 2 (8-dic-2026, firmware registro-300s)

Firmware `nodo_socket_2026-12-08_registro-300s.s37` (sha256 3b9f8941) en los tres radios: registro con el padre cada 300 s (antes 2220 s).

**Diseño:** d0df y d117 en el **mismo sitio** (cerca de la primera posición de d0df, ~96 m del kit). d0de en su punto de campo. Así los dos repetidores quedan a la misma distancia de d0de: si cae su padre, el otro está igual de cerca. La prueba aísla el mecanismo de cambio de padre de la distancia.
Criterio: d0de vuelve a tener ruta por el otro repetidor, sin intervenir los radios, en ≤ 10 min (TBD-1).

| Hora | Evento | Fuente |
|---|---|---|
| 14:28 | d0df y d117 encendidos juntos en el campo | usuario |
| 14:29:28 | d0df con ruta, padre = centro (−76/−83 dBm) | BR |
| 14:29:44 | d117 con ruta, padre = centro (−85/−87 dBm) | BR |
| 14:31:19 | d0de (Pi) encendido en su punto de campo | usuario |
| 14:34 | `/api/health` (uptime 134 s): radio en **Acquire PAN Config** (paso 3, se saltó la autenticación por las claves guardadas), `pending_delivery: 1` con total 38 (todos llegaron al centro: falta el OK de alguno en la Pi). Captura: `IT-05_prueba2_health_1434.png` | celular |
| 14:36 | `/api/health` (uptime 304 s): sigue en **Acquire PAN Config** (~3 min en el paso 3). Captura: `IT-05_prueba2_health_1436.png` | celular |
| 14:40:00 / 14:41:24 | d117 reubicado (con d0df) y reconectado: padre = centro, −75 a −82 dBm (antes −85/−95) | BR |
| 14:42 | `/api/health` (uptime 643 s): radio en **Configure Routing** (paso 4). Pasó el paso 3 tras ~8 min (después de reubicar d117 y ajustar la antena de d0df). Captura: `IT-05_prueba2_health_1442.png` | celular |
| 14:41:36 → 14:46 | **d0df se desconectó** al acomodarle la antena (confirmado por el usuario): última trama 14:41:36, ping con NOACK a las 14:46. d0de seguía en el paso 4 (Configure Routing) | BR / usuario |
| 14:48:35 / 14:49:36 | d0df reconectado: **padre = d117** (2 saltos: d0df → d117 → centro), −77/−81 dBm | BR |
| 14:52 | `/api/health` (uptime 1241 s): sigue en **Configure Routing** (paso 4) desde ≤14:42 (≥10 min), con d117 y d0df disponibles desde 14:49:36. Ninguna trama de d0de en el BR. Captura: `IT-05_prueba2_health_1452.png` | celular |
| **15:03:34 / 15:03:40** | **d0de unido**: DHCP reenviado por d0df y ruta con **padre = d0df** (2 saltos: d0de → d0df → centro). La Pi se había reiniciado hacia las 15:01 (uptime 454 s a las 15:08:5x): unión en **~2,6 min tras el reinicio** en la ubicación nueva. Antes, desde las 14:31, estuvo ~30 min atascado en los pasos 3 y 4 | BR |
| ~15:01 | Usuario **desconecta y reconecta la Pi** (d0de) en el mismo punto, antes de ir a mover d0df | usuario |
| ~15:06 | Usuario cambia de ubicación **d0df** (el padre de d0de) | usuario |
| 15:07:03 / 15:08:05 | d0df reconectado en el sitio nuevo: padre = centro (alterno d117), −80/−82 dBm | BR |
| 15:08:08 | El centro oye directo un DIO de d0de a −97 dBm (d0de ya es router de la red) | BR |
| 15:08 | `/api/health`: **Operational**, link up, uptime 454 s (la Pi se reinició ~15:01), `pending_delivery: 1`. Captura: `IT-05_prueba2_health_1508.png` | celular |
| **15:13:16** | **Usuario desenchufa d0df** (padre de d0de). Inicio de la medición de recuperación | usuario |
| 15:14 | `/api/health` (~1 min tras el corte): **Operational**, link up, pending 1. Captura: `IT-05_prueba2_health_1514.png` | celular |
| 15:17:17 | Único rastro de d0de tras el corte: anuncio de red (adv) oído directo a −101 dBm: sigue creyéndose unido | BR |
| **15:23:16** | **Fin del plazo (10 min): d0de no cambió de padre.** Sin ruta nueva, sin tráfico por d117 (vivo, −74/−81 dBm todo el tiempo) | BR |

## Resultado de la prueba 2

| Requisito | Resultado |
|---|---|
| WL-SIS-04 (recuperación sola ≤ 10 min) | **No cumple.** Con el registro con el padre a 300 s (antes 2220 s), d0de no se pasó a d117 en 10 min, con d117 en el mismo sitio que d0df y con buena señal. |

**Conclusión:** con este firmware F4 sigue. Nota de las 15:40: la consola del d117 confirma que la opción se acepta (`registro con el padre = 300 s: OK`), pero el centro sigue registrando 2220 s, así que el cambio no llegó a la red. Esta prueba **no** valida ni descarta la hipótesis de los 37 min. Junto con F9 (atascado en la unión, solo avanza al reiniciar), la recuperación no puede depender solo del stack del radio: se necesita el vigilante en la Pi (`wisun disconnect` + `wisun join_fan11`), que es la práctica de las redes de medidores (CG-Mesh: sin noticias del centro → separarse y volver a unirse).
| 15:28:50 | Usuario reinicia la Pi (d0de) con d0df todavía apagado: recuperación manual (equivale al vigilante) | usuario |
