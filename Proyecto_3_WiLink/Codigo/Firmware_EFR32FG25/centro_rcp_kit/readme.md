# `centro_rcp_kit` — radio del centro de recepción WiLink

Firmware del radio del **centro de recepción**: la radio board **BRD4270B** (EFR32FG25B222F1920IM56, ID …2361) montada en la placa **BRD4002A** del kit Silicon Labs FG25-PK6011A. Se creó con la plantilla *Wi-SUN – RCP* de Simplicity SDK 2026.6.2.

## Papel en la red

Es un **radio coprocesador (RCP)**: solo maneja las capas bajas de IEEE 802.15.4g (modulación a 902–928 MHz, salto de frecuencia, acceso al canal, confirmaciones y cifrado de cada trama). Todo lo demás lo hace el **PC con Linux** del centro, al que va conectado por USB:

```
Radio BRD4270B (este firmware) ── USB (puerto serie virtual del kit, 921600, RTS/CTS, CPC cifrado) ──► PC con Linux: cpcd → wsbrd (tun0) → centro.py
```

En WiLink el computador del centro es **un PC con Linux**, no una Raspberry Pi.

## Qué se cambió frente a la plantilla

| Archivo | Cambio |
|---|---|
| `config/sl_cpc_drv_uart_eusart_vcom_config.h` | Velocidad de la UART de 115200 a **921600 baudios**, con control de flujo RTS/CTS (EUSART0: TX PA08, RX PA09, CTS PA10, RTS PA00) |

El resto de `config/` conserva los valores de la plantilla. El enlace con el PC va cifrado con CPC (vinculación ECDH, `config/sl_cpc_security_config.h`).

## Compilar y grabar

- **Compilar:** importar esta carpeta en Simplicity Studio 6 (abre `wisun_rcp_centro.slcp`), que regenera `autogen/` y `cmake_gcc/`.
- **Imagen lista:** `../imagenes/wisun_rcp_centro.s37`.
- **Grabar:** [INSTALACION.md, sección 2.1](../../../INSTALACION.md#21-programar-el-radio-del-kit). Comprobar antes que el identificador termina en **2361**.
- Después de grabarlo hay que repetir la vinculación de `cpcd` (`--bind ecdh`).

Antes de usar el kit, revisar que el interruptor de alimentación de la BRD4002A esté en **AEM** y que la antena esté puesta en la radio board.
