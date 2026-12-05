# Firmware de los radios EFR32FG25

> Pendiente de subir.

| Subcarpeta prevista | Proyecto de Simplicity Studio | Imagen | Radio |
|---|---|---|---|
| `centro_rcp_kit/` | Wi-SUN RCP + CPC ECDH, EUSART0 PA08/PA09/PA10/PA00, 921600 con RTS/CTS | `wisun_rcp_centro.s37` | Kit del centro: BRD4270B, EFR32FG25B222F1920IM56 (…2361) |
| `wisun_soc_socket/` | Wi-SUN SoC Socket, EUSART PA08/PA09, 115200 | `nodo_soc_socket_uart.s37` | Módulos WS8858FLS (punto d0de y repetidor d0df), EFR32FG25A221F1920IM56 |
| `centro_hat_rcp/` *(histórico)* | Wi-SUN RCP + CPC ECDH, PB00/PB01, 115200, sin flujo | `centro_rcp_hat.s37` | HAT de la Raspberry Pi 5 (V1, ya no se usa) |

SDK: Simplicity SDK 2026.6.2 · Simplicity Studio 6. Programación: ver [INSTALACION.md, sección 2](../../INSTALACION.md#2-firmware-de-los-radios).
