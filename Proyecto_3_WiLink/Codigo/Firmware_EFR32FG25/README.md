# Firmware de los radios EFR32FG25

SDK: Simplicity SDK 2026.6.2 · Simplicity Studio 6. Para compilar: importar la carpeta del proyecto en Simplicity Studio (abre el `.slcp`), que regenera `autogen/` y `cmake_gcc/`. Programación: ver [INSTALACION.md, sección 2](../../INSTALACION.md#2-firmware-de-los-radios).

| Carpeta | Proyecto | Configuración | Imagen | Radio |
|---|---|---|---|---|
| [`centro_rcp_kit/`](centro_rcp_kit/) | `wisun_rcp_centro` (plantilla *Wi-SUN – RCP*) | RCP + CPC con seguridad ECDH, EUSART0 PA08/PA09/PA10/PA00, 921600 con RTS/CTS | `imagenes/wisun_rcp_centro.s37` | Kit del centro: BRD4270B, EFR32FG25B222F1920IM56 (…2361) |
| [`nodo_socket/`](nodo_socket/) | `nodo_socket` (plantilla *Wi-SUN – SoC Socket*) | EUSART PA08 TX / PA09 RX, 115200, sin flujo; UDP 1234 (eco), TCP 4567; **CLI de 256 bytes**; red `WILINK` | `imagenes/nodo_socket.s37` | Módulos WS8858FLS, EFR32FG25A221F1920IM56 |

## Imágenes (`imagenes/`)

| Imagen | Fecha | Uso |
|---|---|---|
| `wisun_rcp_centro.s37` | 4-dic-2026 | RCP del centro V2 (compilada de `centro_rcp_kit/`) |
| `nodo_socket.s37` | 8-dic-2026 | SoC Socket compilado de `nodo_socket/`: consola de 256 caracteres, red `WILINK` por defecto y ajustes de conexión de `app.c`. Grabada en d0de, d0df y d117 |
| `nodo_soc_socket_uart.s37` | 20-nov-2026 | *Histórico:* SoC Socket anterior (consola de 128 caracteres). Ya no está grabada en ningún radio: d0de, d0df y d117 tienen `nodo_socket.s37` |
| `centro_rcp_hat.s37` | 20-nov-2026 | *Histórico:* RCP de la HAT de la Raspberry Pi 5 (V1, ya no se usa; en V2 el centro es el PC con Linux + kit) |

Comprobar una imagen: `sha256sum -c SHA256SUMS` dentro de `imagenes/`.
