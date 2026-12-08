# Cobertura en habitación — 8-dic-2026 (~12:25)

Firmware limpio en los tres radios (`nodo_socket_2026-12-08_sin-sensibilidad.s37`, sha256 01994ce0). Todos en la misma habitación que el kit, padre = centro.
Señal leída de wsbrd (D-Bus `Nodes`): rsl = cómo oye el centro al radio; rsl_adv = cómo oye el radio al centro.

| Radio | Distancia al kit (medida por el usuario) | rsl | rsl_adv |
|---|---|---|---|
| d0de | 9 ft 10 in ≈ 3,00 m | −45 dBm | −56 dBm |
| d0df | 13 ft 5 in ≈ 4,09 m | −37 dBm | −46 dBm |
| d117 | 17 ft 4 in ≈ 5,28 m | −46 dBm | −55 dBm |

Observaciones:
- En los tres, el radio oye al centro ~9–11 dB peor que el centro al radio (rsl_adv < rsl).
- A estas distancias la señal no sigue la distancia (d0de, el más cercano, no es el más fuerte): manda la orientación de la antena y los rebotes en la habitación. Sirve como línea base de que los tres radios transmiten y reciben de forma parecida (±9 dB), no para predecir alcance en campo.
- Falta la señal entre radios (necesita la consola de un radio por el CH340).

# Afuera — d117 (8-dic)

| Hora | Evento / medida |
|---|---|
| ~12:29:06 | d117 encendido en su nuevo sitio: 177 ft 9 in ≈ 54,2 m del kit (medido por el usuario) |
| 12:29:49 | DHCP |
| 12:29:51 | Ruta aceptada, padre = centro (~45 s desde que empecé a vigilar) |
| 12:29:52 | rsl −63 dBm, rsl_adv −65 dBm |
| (encendido: hora por confirmar) | d0df en su nuevo sitio: 138 ft 9 in ≈ 42,3 m de d117 → ≈ 96,5 m del kit (suma de tramos, si están en línea; dato del usuario) |
| 12:36:44 | Primera trama de d0df (adv-sol) a −95 dBm, directo al centro |
| 12:37:34 | DHCP directo al centro (no por d117) |
| 12:37:37 | Ruta aceptada: **padre = centro (1 salto)**, no d117 |
| 12:37:52 | d0df: rsl −79 dBm (promedio de wsbrd); tramas sueltas entre −82 y −101 dBm. d117: rsl −66 / rsl_adv −65 |

Nota: d0df a ~96 m del kit escoge al centro aunque lo oye en el límite (−85 a −101 dBm por trama). Su vecino d117 está a 42 m (no se puede leer desde el centro). Se observa si RPL cambia de padre solo al subir el ETX del enlace directo.
| 12:38:10 | DAO de d0df con padres: centro (preferido, path-ctl-bit 0 y 1) y **d117 (alterno, bit 2)** |
| ~12:41:08 | d0de (punto de acceso Wi-Fi) encendido en su sitio: 148 ft 8 in ≈ 45,3 m de d0df → ≈ 141,8 m del kit (suma de tramos, si están en línea; dato del usuario) |
| 12:43:02 | Ruta de d0de aceptada: **padre = d0df** (preferido). Cadena: d0de → d0df → centro (2 saltos), sin intervención (sin listas de MAC) |
| 12:43:44 | Ping d0de 10×: **0 % pérdida**, prom. 2,35 s (0,52–5,19 s). Ping d0df 5×: 0 % pérdida, 208 ms. El centro no recibió tramas directas de d0de. Evidencia: `IT-05_d0de_via_d0df_2026-12-08.log` |

Resumen de la cadena (distancias medidas por el usuario, tramo a tramo):

| Tramo | Distancia |
|---|---|
| Kit → d117 | 177 ft 9 in ≈ 54,2 m |
| d117 → d0df | 138 ft 9 in ≈ 42,3 m |
| d0df → d0de | 148 ft 8 in ≈ 45,3 m |
| Kit → d0de (suma, si en línea) | ≈ 141,8 m |
