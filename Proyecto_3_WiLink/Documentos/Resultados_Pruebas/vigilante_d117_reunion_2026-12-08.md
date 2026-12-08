# Vigilante de la Pi — prueba de la reunión en un radio real (8-dic-2026)

**Objetivo:** comprobar que las dos órdenes que usa el vigilante de `mesh.py` (`wisun disconnect`, pausa de 3 s, `wisun join_fan11`) sacan al radio de la red y lo vuelven a unir solo, sin reiniciarlo.

**Montaje:** d117 (firmware `nodo_socket_2026-12-08_registro-300s.s37`) con su consola conectada al PC por USB-UART (CP2102). El centro es su padre. Las órdenes se escribieron en la consola desde el PC, igual que lo hará la Pi.

| Hora | Evento (consola del d117) |
|---|---|
| 15:48:00 | `wisun.join_state = Operational (5)`, padre = centro |
| 15:48:07 | `wisun disconnect` → `[Disconnecting]` |
| 15:48:08 | `[Disconnected]`; el centro recibe un ARO del d117 (baja ordenada, `lifetime:0` en su tabla) |
| 15:48:11 | `wisun join_fan11` → `Acquire PAN Config (3)`, `[Connecting to "WILINK"]` |
| 15:48:43 | `Configure Routing (4)` |
| 15:49:34 | `Operational (5)`, misma dirección `fd12:3456::4e97:a1ff:fe68:d117`; el centro registra la ruta (`transit new … path-ctl-bit=0`) |

**Resultado: cumple.** El radio volvió a Operational **1 min 23 s** después de `join_fan11` (1 min 27 s desde `disconnect`). Empezó directamente en el paso 3: no repitió la autenticación, porque las claves quedaron guardadas en el radio.

**Observaciones:**
- Al volver a unirse, el registro llegó otra vez con 2220 s (`src:'ARO' lifetime:2220` a las 15:49:32). Esto confirma que `REGISTRATION_LIFETIME_S = 300` no cambia el registro que recibe el padre (ver F4 en `Registro_fallas_2026-12-08.md`).
- Falta la prueba en campo con la Pi: d0de en su punto, desconectar su padre y ver que el vigilante lo reúne solo (≤ 8 min sin OK + ~1,5 min de unión).

Evidencia: `consola_d117_2026-12-08.log` (líneas de 15:48–15:49) y `vigilante_d117_reunion_2026-12-08_centro.log` (registro del centro).
