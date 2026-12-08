# IT-05 / WL-SIS-04 — Recuperación al caer el repetidor d0df (8-dic-2026)

Firmware limpio en los tres radios (01994ce0: PAN timeout 10 min, sin reutilizar padre anterior).
Antes del corte (12:55, panel): d0de → d0df → centro (2 saltos); d0df directo al centro (−87 dBm); d117 directo al centro (−70 dBm). Ver `IT-05_recuperacion_2026-12-08_antes.log`.
Criterio: d0de vuelve a tener ruta al centro sin intervenir los radios en ≤ TBD-1 (propuesta 10 min).

| Hora | Evento | Fuente |
|---|---|---|
| 12:55 | Usuario desenchufa d0df | usuario |
| 12:55:13 | Última trama recibida de d0df (−93 dBm) | registro del BR |
| 12:55–13:06:30 | Sin ruta nueva de d0de (ni por d117 ni directa); el BR no oye a d0de. Sin NOACK ni congestión | registro del BR |
| 13:06:30 | **Intento 1 cerrado: d0de no recupera en 11,5 min** con d117 a ~87 m (por tramos: 42,3 + 45,3 m). Causa probable: d117 fuera de alcance de d0de (por distancia) | — |
| ~13:06 | Usuario mueve d117 más cerca de d0de (sin tocar la Pi). d0df sigue apagado | usuario |
| 13:07:41 | Usuario: d117 encendido en su nueva posición, a 122 ft 10 in ≈ 37,4 m de d0de (dato del usuario) | usuario |
| 13:10:09 | d117 vuelve a tener ruta: padre = centro, −76 dBm (unión en ~2,5 min) | registro del BR |
| 13:10–13:17 | Ninguna trama de d0de en el BR, ni reenviada por d117 | registro del BR |
| 13:17 | `/api/health` de la Pi desde el celular: radio **`join_state: Operational`**, `link: up`, `last_error: null`, `pending_delivery: 0`. El radio cree que sigue conectado (a d0df, apagado). Captura: `IT-05_recuperacion_2026-12-08_health_1317.png` | celular del usuario |

Observaciones a las 13:17:
- Se repite **F4**: sin tráfico, d0de no detecta que perdió a su padre (22 min después del corte). Probablemente sigue oyendo la configuración de la red que anuncia d117, por lo que tampoco vence el PAN timeout (10 min).
- **Reloj de la Pi corrido:** `time_utc` = 2026-12-06T06:36:20Z cuando la hora real era 2026-12-08 18:17Z (la Pi no tiene RTC ni internet). Las horas `created_at` de la Pi no sirven para medir tiempos contra el centro sin corregirlas.
| ~13:23:30 | Usuario envía un reporte desde el celular (portal de la Pi). Reintentos esperados de la Pi: 40 s, 1, 2, 4, 8, 10 min | usuario |
| 13:25 | `/api/health`: `join_state: Operational`, `pending_delivery: 1` (el reporte nuevo espera confirmación), total 37. Pi `time_utc` 06:44:10Z del 6-dic ↔ 13:25 hora del celular (desfase de la Pi ≈ −59 h 41 min, ±1 min). Captura: `IT-05_recuperacion_2026-12-08_health_1325.png` | celular |
| 13:25:45 | Nada de d0de en el BR; solo anuncios de d117 | registro del BR |

Nota: gt-mesh lee `wisun get wisun` del radio cada 5 s (mesh.py, POLL_SECONDS=5): «Operational» es el estado real del radio, no un valor guardado.
| 13:28:53 | Usuario vuelve a conectar d0df (en su sitio anterior, ~45 m de d0de). Prueba: ¿d0de vuelve a enviar por d0df? | usuario |
| 13:30:11 / 13:31:16 | d0df pide configuración (−80 dBm) y queda con ruta: padre = centro (unión en ~2,4 min desde que se reconectó) | registro del BR |
| 13:35:11 | **Llega CR-0039** (LANUBIA turno 38, «Colegio San Pio X», «Incendio de vehiculo: Sisisisi»), 1 recepción, OK devuelto. Entra como trama de datos **desde d0df** (−80 dBm): d0de volvió a enviar por d0df. El centro avisa: **FALTA el turno 37** de LANUBIA | `IT-E2E_centro_2026-12-08.log`, registro del BR |

Conclusión parcial (13:35): d0de solo vuelve a entregar cuando regresa su padre original (d0df), ~4 min después de que d0df se reconectó. Con d0df apagado 36 min y d117 encendido a ~37 m, d0de no cambió de padre (estado `Operational` todo el tiempo). **Se confirma F4 con el firmware limpio. WL-SIS-04 no se cumple.**
| 13:35 | `/api/health`: total 38, **pending_delivery 1** (turno 37 sigue en cola; el 38 ya confirmado), radio Operational. Captura: `IT-05_recuperacion_2026-12-08_health_1335.png` | celular |
| — | Usuario confirma: el turno 38 («Sisisisi») es un **segundo reporte** que envió después del de las 13:23 (turno 37, aún en cola) | usuario |
| **13:38:32** | **Llega CR-0040** (LANUBIA turno 37, «Revisar que d0de cambie de padre»), 1 recepción, OK devuelto. Coincide con el 5.º intento de la Pi (espera 1, 2, 4, 8 min). Tiempo envío → confirmación ≈ **15 min** (enviado ~13:23:30) | `IT-E2E_centro_2026-12-08.log` |

## Resultado

| Requisito | Resultado |
|---|---|
| WL-SIS-04 (recuperación sola ≤ 10 min) | **No cumple.** Con d0df apagado 36 min, d0de nunca cambió a d117 (a ~87 m y luego a ~37 m); el radio siguió en `Operational`. Solo volvió a entregar cuando regresó d0df. Falla F4 reproducida con el firmware limpio (01994ce0) |
| WL-MIS-02 (cada reporte, una vez, con enlace intermitente) | **Evidencia a favor.** Turno 37, creado con el repetidor caído, no se perdió: llegó solo al volver el camino (13:38:32), 1 recepción, sin duplicado. El centro avisó del turno faltante mientras tanto (WL-CEN-06) |
| WL-SIS-07 (confirmación ≤ 120 s) | Con el enlace caído no se cumple: el turno 37 tardó ~15 min (espera del padre + intervalo de reintentos) |
