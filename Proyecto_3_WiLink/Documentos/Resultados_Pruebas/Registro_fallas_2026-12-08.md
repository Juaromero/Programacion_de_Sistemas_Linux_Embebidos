# Registro de fallas — 8-dic-2026

Continúa el registro del 7-dic (`Registro_fallas_2026-12-07.md`, F1–F7). Centro = PC + kit (BR), red WILINK, PAN cc87.

## F4 (repetida) — d0de no cambia de padre cuando cae d0df

- **Firmware:** limpio (`nodo_socket_2026-12-08_sin-sensibilidad.s37`, sha256 01994ce0).
- **Qué pasó:** con d0df apagado de 12:55 a 13:29, d0de siguió en `Operational` y nunca se pasó a d117, ni con d117 a ~87 m ni a ~37 m. Solo volvió a entregar cuando regresó d0df (13:35).
- **Evidencia:** `IT-05_recuperacion_2026-12-08.md` (más capturas de `/api/health`).
- **Causa probable:** el radio comprueba que su padre sigue vivo al renovar el registro de su dirección, y eso ocurre cada `REGISTRATION_LIFETIME_S` = 2220 s (37 min) por defecto; d0de estuvo ~36 min sin notar la caída.
- **Acción:** firmware `nodo_socket_2026-12-08_registro-300s.s37` (sha256 3b9f8941) con el registro a 300 s, grabado en los tres radios a las ~13:55.
- **Resultado (15:14–15:23, prueba 2):** no resolvió F4; d0de siguió 10 min con el padre caído.
- **Comprobación del ajuste (15:40, consola del d117 por USB-UART):** el radio arranca con `[WILINK] registro con el padre = 300 s: OK (0x0000)`, es decir, el stack acepta la opción. Pero el centro sigue guardando el registro del d117 con 2220 s (`src:'ARO' lifetime:2220` a las 15:39:52, ya con este firmware). La opción se acepta pero no cambia el registro que llega al padre. Por eso la prueba 2 no midió el efecto de 300 s, y la causa de F4 sigue sin confirmar.
- **Decisión:** no depender del stack del radio para la recuperación. Se pasa al vigilante en la Pi (ver F9).

## F8 — Tras grabar con borrado completo, los radios lejanos no logran autenticarse

- **Contexto:** radios grabados con `--masserase` (firmware registro-300s), BR arrancado a las 14:01:25 con rutas viejas borradas. Radios encendidos directamente en sus sitios de campo (~14:07).
- **Qué pasó:**
  - d0df (~96 m del centro) buscó la red a las 14:07:01 (−97 dBm), empezó la autenticación EAPOL a las 14:07:58 (−88 dBm), se cortó a las 14:08:00 y a las 14:11 volvió a buscar la red desde cero (−94/−96 dBm).
  - d117 (a más de 100 m del centro) y d0de no aparecieron: solo pueden entrar a través de un repetidor ya unido.
- **Causa:** `--masserase` borra las claves guardadas en el radio. La primera autenticación (EAP-TLS + intercambio de claves) necesita muchas tramas y se corta en un enlace en el límite. Con las claves guardadas, la reconexión salta ese paso y funciona con señal débil (la mañana del 8-dic d0df se reconectó en el mismo sitio en ~2,4 min).
- **Procedimiento (regla de operación):**
  1. Después de grabar (o de un borrado de fábrica), **encender todos los radios cerca del centro** (buena señal, mejor que ~−80 dBm) y esperar a que los tres queden unidos (`transit new` en el BR, o el panel).
  2. Solo entonces llevarlos a sus sitios de campo: se reconectan con las claves guardadas.
  3. Borrar también los archivos `rpl-…` del BR tras cada `--masserase` (ver F7).
- **Estado:** procedimiento definido; debe ir al manual de puesta en marcha (bring-up, WL-SIS-10) al subir al repositorio.

### F8 — resultado al acercar los radios (14:16–14:24)

| Radio | Autenticación | DHCP | Ruta (padre) | Señal | Unión |
|---|---|---|---|---|---|
| d117 | 14:16:47 | 14:18:31 | 14:18:33 (centro) | −70/−77 dBm | ~2 min |
| d0df | 14:17:03 | 14:18:40 | 14:18:43 (centro) | −74/−81 dBm | ~2 min |
| d0de | 14:16:54 (−89 dBm, se corta); tras reiniciar la Pi más cerca: 14:23:13 (−37 dBm) | 14:24:23 | 14:24:25 (centro) | −36/−38 dBm | ~1,2 min tras el reinicio |

- d0de, aun «en el mismo lugar» que los repetidores, llegaba al centro ~13–15 dB más débil (−86/−89 dBm) y se cortó 3 veces en la autenticación: posible problema de antena o de posición de la Pi (pendiente de revisar).
- Uniones ≤ 5 min en las tres (evidencia para WL-SIS-02).
| 14:28:23 | Usuario enciende d117 y d0df **juntos en el mismo sitio**, cerca de la primera posición de d0df (~96 m del kit). d0de unido cerca del kit (padre = centro, 14:24:25) | usuario |
| 14:28:55 | Usuario desconecta la Pi (d0de) para encenderla en su punto de campo; luego se repetirá la prueba de caída de d0df (F4) con el firmware registro-300s | usuario |
| 14:29:28 / 14:29:44 | d0df y d117 reconectados desde el campo sin repetir EAPOL (claves guardadas): padre = centro, ~1,1–1,4 min desde el encendido | registro del BR |

## F9 — d0de se queda atascado en la unión (pasos 3 y 4) y solo avanza al reiniciarlo

- **Firmware:** registro-300s (3b9f8941). Claves guardadas (se saltó la autenticación).
- **Qué pasó:** d0de encendido en su punto de campo a las 14:31. Se quedó en **Acquire PAN Config (3)** hasta ~14:42 y luego en **Configure Routing (4)** hasta las 15:01 (≥19 min), aun después de reubicar d117 (14:41, −75/−82 dBm al centro) y de que d0df volviera (14:49). El BR no recibió ninguna trama de d0de en ese tiempo.
- **Recuperación:** el usuario desconectó y reconectó la Pi (~15:01) **en el mismo punto**: d0de quedó unido por d0df a las **15:03:40 (~2,6 min)**.
- **Evidencia:** `IT-05_recuperacion_2026-12-08_prueba2.md` y capturas `IT-05_prueba2_health_14xx.png` / `_1508.png`.
- **Lectura:** con los mismos vecinos y la misma ubicación, el reinicio resolvió lo que 19 min de espera no; apunta a que el radio se queda atascado en la máquina de unión (parecido al caso que Silicon Labs corrigió en 2.11: «nodo atascado en el paso 4 hasta el PAN timeout»), no solo a la señal. Superó además el PAN timeout configurado (10 min).
- **Acción propuesta:** vigilante en la Pi (`mesh.py`): si el radio no llega a `Operational` en N min (p. ej. 8), o pasa N min sin confirmaciones con reportes pendientes, ordenar `wisun disconnect` + `wisun join_fan11` (reinicio blando del radio, sin reiniciar la Pi), como mucho una vez cada 10 min. Es la capa 2 propuesta para F4.
