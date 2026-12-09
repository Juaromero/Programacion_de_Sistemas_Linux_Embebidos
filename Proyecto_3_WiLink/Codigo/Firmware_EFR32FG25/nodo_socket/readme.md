# `nodo_socket` — radio del punto de acceso y de los repetidores WiLink

Firmware de los módulos **WS8858FLS** (EFR32FG25A221F1920IM56): el radio del **punto de acceso GT01 «LaNubia»** (d0de, conectado a la Raspberry Pi 4 del punto) y los **repetidores** (d0df y d117). Se creó con la plantilla *Wi-SUN – SoC Socket* de Simplicity SDK 2026.6.2.

## Papel en la red

Toda la pila Wi-SUN corre en el chip, así que el radio funciona solo, con una batería:

- **Se une solo** a la red del centro (`WILINK`, dominio NA, plan de canales 1, PHY 0x02): se autentica con EAP-TLS, recibe su IPv6 (`fd12:3456::…`) y se registra en el árbol de rutas RPL.
- **Enruta** los paquetes de los demás nodos, por eso el mismo firmware sirve de **repetidor**.
- **Consola de texto** por UART (EUSART0: TX PA08, RX PA09, 115200 baudios, sin control de flujo). La Pi 4 del punto la usa para enviar los reportes al centro.
- **Servidores de eco:** UDP en el puerto **1234** y TCP en el **4567**. Arrancan solos y devuelven todo lo que reciben (prueba IT-03).

## Comandos de la consola que usa WiLink

| Comando | Qué hace |
|---|---|
| `wisun get wisun` | Estado del radio; unido = `join_state = Operational (5)` |
| `wisun get wisun.ip_address_border_router` | Border Router al que está unido; debe ser el centro (`fd12:3456::b635:22ff:fe98:2361`) |
| `wisun set wisun.network_name WILINK` + `wisun save` | Pone y guarda el nombre de la red |
| `wisun udp_client` | Abre un socket UDP; responde `[Socket created: N]` |
| `wisun socket_write <N> <ipv6> <puerto> <texto>` | Envía un datagrama UDP (sin espacios en el texto: se usa `_`) |
| `wisun socket_read <N>` | Lee lo recibido en el socket (por ejemplo, `OK\|LANUBIA\|7\|CR-0007`) |
| `wisun socket_close <N>` | Cierra el socket |
| `wisun disconnect` y `wisun join_fan11` | Sale de la red y vuelve a unirse |

**Nunca usar `wisun reset`:** borra la configuración guardada del radio. Desde el 8-dic la imagen `nodo_socket.s37` ya trae `WILINK` como nombre de red. Si un radio tiene otro nombre guardado, hay que ponerle `WILINK` y guardarlo, o se unirá a otra red cercana (defecto 38 del Documento 2). El protocolo completo está en el [Documento 3](../../../Documentos/03_Protocolo_Punto_Centro.md).

## Qué se cambió frente a la plantilla

| Archivo | Cambio |
|---|---|
| `config/sl_cli_config.h` | Consola de **256 caracteres** por comando (la plantilla trae 128), para que quepan reportes más largos |
| `config/sl_iostream_eusart_vcom_config.h` | UART de la consola en PA08/PA09, 115200, sin control de flujo |
| `config/wisun/wisun_settings.wisunconf` | Nombre de red `WILINK` (la plantilla trae `Wi-SUN Network`) |
| `app.c` (`wilink_ajustes_padre()`) | Ajustes de conexión en cada arranque: 10 min sin contacto con el centro antes de buscar otra red (60 por defecto), buscar padre de nuevo al arrancar en vez de reusar el anterior, y registro con el padre de 300 s (2220 por defecto). El de 300 s no tuvo efecto: el centro sigue recibiendo 2220 s (Documento 2, sección 4.8). Cada ajuste se informa por consola con `[WILINK] …` |

La configuración de la red (`config/wisun/wisun_settings.wisunconf`) debe coincidir con `Codigo/Configuracion/wsbrd.conf`. El certificado y la llave del nodo son los **de ejemplo de Silicon Labs**: sirven para el laboratorio, no para un despliegue real.

## Compilar y grabar

- **Compilar:** importar esta carpeta en Simplicity Studio 6 (abre `nodo_socket.slcp`), que regenera `autogen/` y `cmake_gcc/`.
- **Imagen lista:** `../imagenes/nodo_socket.s37`.
- **Grabar** con el mismo kit del centro, sin la BRD4270B puesta: [INSTALACION.md, sección 2.2](../../../INSTALACION.md#22-programar-un-módulo-ws8858fls-con-el-mismo-kit). Comprobar antes que el identificador **no** termina en 2361.
