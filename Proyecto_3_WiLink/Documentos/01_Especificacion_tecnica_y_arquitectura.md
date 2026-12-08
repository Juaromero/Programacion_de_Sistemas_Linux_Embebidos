# Documento 1 — Especificación técnica y arquitectura del sistema

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026
Integrantes y roles: ver [Documento 4](04_Declaracion_participacion.md).

**Contenido:** [1. Descripción](#1-descripción-del-sistema) · [2. Decisiones de diseño](#2-decisiones-de-diseño) · [3. Requerimientos](#3-requerimientos-y-restricciones) · [4. Parámetros de la red](#4-parámetros-de-la-red-wi-sun) · [5. Firmware](#5-firmware-de-los-radios) · [6. Diagramas de flujo](#6-diagramas-de-flujo)

---

## 1. Descripción del sistema

WiLink es una red de comunicación de emergencia que no depende de la red eléctrica, de la red celular ni de internet. Los ciudadanos piden ayuda por Wi-Fi en **puntos de encuentro**. Cada reporte viaja por una **malla Wi-SUN** (IEEE 802.15.4g, 902–928 MHz) montada en los postes del alumbrado público hasta un **centro de mando** en la Estación de Bomberos Fundadores de Manizales, donde se atiende desde un panel web.

El contexto del diseño es el escenario del sismo de magnitud 7,4 del 10 de agosto de 2026 en Manizales, con 211 heridos y caída de la energía, del celular y de internet. Se eligió la Estación Fundadores porque es la central de comunicaciones 24/7 de Bomberos y aloja el sistema de alerta temprana del Nevado del Ruiz.

### 1.1 Alcance

- **Incluido:**
  - Centro de mando: kit FG25-PK6011A como Border Router RCP + PC con Linux con `cpcd`, `wsbrd` y `centro.py`.
  - Punto de acceso: Raspberry Pi 4 + módulo WS8858FLS con firmware SoC Socket.
  - Repetidores: módulos WS8858FLS con batería.
  - Protocolo de reportes entre el punto y el centro, y panel web de Bomberos.
- **No incluido en esta versión:** mediciones de alcance, potencia de transmisión, cobertura, capacidad y consumo; certificados propios (se usan los de ejemplo de `wsbrd`); alimentación solar de los nodos.
- **Piloto planteado:** UNAL sede La Nubia y luego el barrio La Enea (46 nodos solares en postes y 9 puntos, 5 de recepción y 4 de acceso, por ≈ $15 millones).

### 1.2 Diagrama de bloques del sistema

```mermaid
flowchart LR
    subgraph PUNTO["Punto de encuentro GT01 «LaNubia»"]
        CEL["📱 Ciudadano"] -- Wi-Fi --> PORTAL["Raspberry Pi 4<br/>portal cautivo + cola SQLite"]
        PORTAL -- "UART3 · 115200 · sin RTS/CTS<br/>comandos de consola" --> NP["WS8858FLS d0de<br/>SoC Socket"]
    end
    subgraph MALLA["Malla Wi-SUN (postes)"]
        NR["WS8858FLS d0df<br/>SoC Socket (repetidor)"]
    end
    subgraph CENTRO["Centro de mando (Bomberos Fundadores)"]
        KIT["Kit FG25-PK6011A<br/>BRD4002A + BRD4270B<br/>EFR32FG25 RCP (2361)"] -- "USB → VCOM del J-Link<br/>UART 921600 · RTS/CTS<br/>CPC cifrado (ECDH)" --> CPCD["cpcd"]
        subgraph PC["PC con Linux"]
            CPCD -- "instancia cpcd_0" --> WSBRD["wsbrd<br/>RPL · DHCPv6 · EAP-TLS · 6LoWPAN"]
            WSBRD -- "tun0<br/>fd12:3456::/64" --> APP["centro.py<br/>receptor UDP 1234 + SQLite<br/>panel :8080"]
        end
    end
    NP -. "915 MHz" .-> NR
    NR -. "915 MHz" .-> KIT
    NP -. "915 MHz (1 salto)" .-> KIT
    APP --> PANEL["💻📱 Panel de Bomberos"]
```

**Idea clave:** la red Wi-SUN se ve desde Linux como **una red IPv6 más**. Cualquier programa del PC (`ping`, `centro.py`, `wisun_nodos.py`) habla con los nodos por su dirección `fd12:3456::…`, sin saber nada de radio.

### 1.3 Papel de cada pieza

| Pieza | Función |
|---|---|
| **RCP del kit** (EFR32FG25 en la BRD4270B) | "Radio sin cerebro": solo las capas bajas de 802.15.4g. Modula, salta de canal (FHSS), hace CSMA-CA, ACK y reintentos, y cifra cada trama con AES-CCM. No sabe de IPv6, rutas ni autenticación |
| **BRD4002A** | Lleva la BRD4270B, da el USB (VCOM del J-Link) hacia el PC y además sirve de **programador** de los módulos WS8858FLS |
| **cpcd** | Enlace confiable y cifrado PC ↔ radio: tramas con CRC y retransmisión, varios canales lógicos (*endpoints*) sobre un solo UART y cifrado con la clave de vinculación ECDH. Expone la instancia `cpcd_0` |
| **wsbrd** | El cerebro de la red: anuncia la PAN, autentica los nodos (EAP-TLS, entrega las llaves GTK), reparte IPv6 (DHCPv6), es la raíz del árbol RPL, comprime y descomprime 6LoWPAN, propaga el multicast (MPL) y crea `tun0` |
| **centro.py** | Recibe los reportes (UDP 1234), los valida, los guarda (SQLite), responde OK/ERR y sirve el panel |
| **WS8858FLS con SoC Socket** | Nodo autónomo: se une solo, enruta (repetidor), tiene servidor UDP 1234 (eco) y TCP 4567, y consola de comandos |
| **Raspberry Pi 4 del punto** | Wi-Fi + portal + cola. Le dicta los reportes a su radio por la consola UART |

### 1.4 Conexiones

**Centro: kit ↔ PC.** Un solo cable USB. El PC ve el VCOM del J-Link como `/dev/ttyACM0`, pero se usa la ruta fija `/dev/serial/by-id/usb-Silicon_Labs_J-Link_Pro_OB_…-if00`, porque al reconectar el kit a veces aparece como `ttyACM1`. Dentro del kit, la VCOM va al EUSART0 del EFR32FG25:

| Señal | Pin del EFR32FG25 |
|---|---|
| TX | PA08 |
| RX | PA09 |
| CTS | PA10 |
| RTS | PA00 |

**Punto: Raspberry Pi 4 ↔ módulo WS8858FLS** (`dtoverlay=uart3` → `/dev/ttyAMA3`):

| Módulo | Raspberry Pi 4 | Función |
|---|---|---|
| PA08 (TX) | Pin 29 (GPIO5, RXD3) | Radio → Pi |
| PA09 (RX) | Pin 7 (GPIO4, TXD3) | Pi → radio |
| 3V6 | Pin 1 (3,3 V) | Alimentación |
| IOVDD | Pin 17 (3,3 V) | Alimentación de E/S |
| GND | Pin 6 | Tierra |

> **Nunca conectar 5 V al módulo.** No se usan RTS/CTS: el CTS de la UART3 de esta Pi 4 (pin 31, GPIO6) no funcionó en las pruebas.

**Programación de un módulo WS8858FLS con el kit** (sin la BRD4270B puesta): VDD → VRF, GND → GND, DIO → F0, CLK → F1, NRST → F4.

> Pendiente: circuito en Fritzing o foto anotada de cada montaje ([Imagenes/](../Imagenes/)).

---

## 2. Decisiones de diseño

### 2.1 Evolución de la arquitectura

| Versión | Fechas | Centro de mando | Por qué cambió |
|---|---|---|---|
| Pruebas iniciales | Oct-2026 | *Border Router SoC* (toda la pila en el chip del kit) | Es una demostración de Silicon Labs que no escala |
| PC + kit (RCP) | 19-nov | Kit BRD4002A con un módulo como RCP + `cpcd` y `wsbrd` en un PC | Primer ping de punta a punta |
| **V1: Raspberry Pi 5 + HAT** | 20 a 25-nov | Pi 5 con una HAT Wi-SUN (RCP por UART4, 115200, sin RTS/CTS) | La Pi 5 **no era del equipo** y hubo que devolverla |
| **V2: kit FG25-PK6011A + PC** | Desde el 4-dic | Kit BRD4002A + BRD4270B con RCP (921600, RTS/CTS) + PC con Linux | Arquitectura actual |

Las pruebas de red y de software hechas en V1 (unión de nodos, UDP, multisalto, portal → centro → confirmación, panel) usaron el mismo `wsbrd`, la misma configuración de red y el mismo `centro.py`. Solo cambia el radio del centro y el computador que lo aloja, por lo que se **repiten en V2** para tener evidencia de la versión final ([Documento 2](02_Matriz_verificacion_y_plan_de_pruebas.md)).

### 2.2 Wi-SUN frente a otras tecnologías

Wi-SUN FAN es una malla IPv6 estándar pensada para redes de servicios públicos en postes (alumbrado, medidores). Cada nodo enruta los mensajes de los demás, y la red se reorganiza sola si un nodo cae. Frente a **LoRaWAN**, que usa una topología en estrella con *gateways* y un servidor de red, Wi-SUN no necesita infraestructura adicional ni internet, permite comunicación en los dos sentidos (necesaria para confirmar cada reporte) y tiene más ancho de banda (50 kbps o más). La banda de 902–928 MHz es de uso libre en Colombia. *Pendiente: revisar la normativa de la ANE.*

### 2.3 Un solo Border Router

Solo el centro es Border Router. Si los puntos de acceso también lo fueran, cada uno crearía **otra red (otra PAN)** y los reportes no llegarían al centro. Por eso los puntos y los repetidores usan el firmware **SoC Socket**, que se une a la red de otro.

### 2.4 RCP + Linux en el centro, SoC en los nodos

- **Centro (RCP):** la pila Wi-SUN (lo complejo) vive en Linux, donde se puede actualizar, depurar y registrar sin reprogramar el chip. El microcontrolador hace poco trabajo, necesita poca memoria y consume poca energía. Es la arquitectura que Silicon Labs recomienda para producción, y el mismo diseño sirve con cualquier EFR32 con firmware RCP (el kit, la HAT o un radio integrado en el futuro gateway) y con cualquier host Linux (PC, Raspberry Pi u otra SBC).
- **Nodos (SoC Socket):** toda la pila corre en el chip, así que el radio funciona solo con una batería. La Pi del punto le habla por la consola de texto.

### 2.5 Enlace cifrado CPC

El protocolo CPC de Silicon Labs, con seguridad **ECDH**, cifra el enlace UART entre el PC y el radio RCP (`disable_encryption: false`). La clave se acuerda una sola vez (*binding*) y se guarda en `/root/.cpcd/binding.key`, por lo que `cpcd` se ejecuta como root. La seguridad queda en dos niveles: EAP-TLS + AES por radio entre los nodos y el Border Router, y CPC cifrado en el cable entre el radio y el host.

### 2.6 UDP y no CoAP

La primera versión del centro usó **CoAP** (`aiocoap`). El equipo la cambió por **UDP plano** al puerto 1234, porque la consola del SoC Socket envía datagramas UDP directamente (`wisun socket_write`) y CoAP habría exigido otra capa en el punto.

### 2.7 Lenguaje del software del centro

El centro está escrito en **Python 3, solo con la biblioteca estándar** (sin dependencias que instalar). *Pendiente: justificar frente a la recomendación del enunciado de preferir lenguajes compilados, o portar los componentes críticos a C.* `cpcd` y `wsbrd`, que hacen el trabajo pesado, están escritos en C.

### 2.8 Formato de los reportes alineado a CAP 1.2

Los campos de la base de datos siguen el *Common Alerting Protocol* 1.2 (categoría, urgencia y ubicación), para facilitar una exportación futura a sistemas de despacho reales.

---

## 3. Requerimientos y restricciones

Cada requisito dice **qué** debe cumplir WiLink, en una sola frase con «debe», y apunta a su requisito **padre**: misión → sistema → subsistema (centro de mando o punto de acceso). La columna **Fuente** indica de dónde sale: el enunciado del curso, el diseño del equipo, el protocolo del [Documento 3](03_Protocolo_Punto_Centro.md) o una tarea de campo del punto ([resumen de campo](../Codigo/Punto_Acceso_RPi4/RESUMEN-campo-20261205.md)). El criterio de aceptación, el método y el estado de cada uno están en la [matriz de verificación](02_Matriz_verificacion_y_plan_de_pruebas.md#2-matriz-de-verificación).

### 3.1 Misión

| ID | Requisito | Fuente |
|---|---|---|
| WL-MIS-01 | WiLink debe permitir que un ciudadano envíe un reporte de emergencia desde su celular hasta el centro de mando sin usar internet, la red celular ni infraestructura externa. | Diseño |
| WL-MIS-02 | WiLink debe entregar al centro **cada** reporte que el punto acepta, una sola vez, aunque el enlace de radio sea intermitente. | Diseño |
| WL-MIS-03 | El centro debe permitir que Bomberos vea los reportes ordenados por prioridad y registre cuáles ya atendió. | Diseño |
| WL-MIS-04 | Personas no expertas deben poder usar el sistema, ponerlo en marcha y restablecerlo siguiendo el manual. | Enunciado |

### 3.2 Sistema

| ID | Padre | Requisito | Fuente |
|---|---|---|---|
| WL-SIS-01 | MIS-01 | El centro debe formar una red Wi-SUN FAN 1.1 (NA, plan 1, PHY 2) y autenticar con EAP-TLS a cada radio que se une. | Diseño |
| WL-SIS-02 | MIS-01 | Un radio encendido con el centro listo debe quedar unido (EAPOL → DHCPv6 → RPL DAO) en ≤ 5 min. | Diseño |
| WL-SIS-03 | MIS-01 | Un reporte del punto debe llegar al centro, sea directo o a través de repetidores. | Diseño |
| WL-SIS-04 | MIS-02 | La red debe recuperarse sola cuando un nodo cae, sin intervenir los radios, en ≤ **TBD-1** min. | Diseño |
| WL-SIS-05 | MIS-01 | El centro debe arrancar solo al encender (cpcd → wsbrd → centro.py) y reiniciar un servicio que falle. | Diseño |
| WL-SIS-06 | MIS-01 | El punto debe arrancar solo al encender, sin cable de red: firewall → AP → DHCP → portal → gt-mesh. | Tarea 2 |
| WL-SIS-07 | MIS-02 | Un reporte creado en el portal debe quedar confirmado por el centro en ≤ **TBD-2** s. | Diseño |
| WL-SIS-08 | MIS-02 | El sistema debe recibir sin pérdidas una ráfaga de 20 reportes en 1 min. | Diseño |
| WL-SIS-09 | MIS-04 | Una persona ajena al proyecto debe enviar un reporte desde su celular, sin ayuda, en ≤ **TBD-3** min. | Diseño |
| WL-SIS-10 | MIS-04 | El sistema debe tener un procedimiento de puesta en marcha (bring-up) documentado en un manual de usuario. | Enunciado |
| WL-SIS-11 | MIS-04 | Debe existir un mecanismo de restablecimiento de fábrica (factory reset) que vuelva al estado de bring-up y esté protegido contra el uso accidental. | Enunciado |
| WL-SIS-12 | MIS-01 | El sistema debe medir o actuar sobre al menos una variable física (**TBD-4**). | Enunciado |
| WL-SIS-13 | MIS-01 | El sistema debe medir su uso de memoria, CPU, periféricos y canal de red (bytes de entrada y salida, puertos en uso). | Enunciado |
| WL-SIS-14 | MIS-01 | Los equipos deben ir en una carcasa prototipo que deje accesibles la antena y los conectores y no empeore la señal en más de **TBD-5** dB. | Enunciado |

### 3.3 Subsistema centro de mando

| ID | Padre | Requisito | Fuente |
|---|---|---|---|
| WL-CEN-01 | SIS-01 | El PC debe comunicarse con el radio del kit por un enlace CPC cifrado (ECDH) a 921600 baudios con RTS/CTS, por la ruta fija `/dev/serial/by-id/…`. | Enunciado |
| WL-CEN-02 | MIS-02 | El centro debe aceptar los formatos de reporte completo (`PUNTO\|turno\|Tn\|Cn\|sector\|nombre\|referencia\|detalle`) y corto (`tipo;punto;turno;ubicacion;nombre`), y guardar todo lo demás como mensaje libre. | Documento 3 |
| WL-CEN-03 | MIS-03 | El centro debe asignar a cada reporte nuevo un radicado `CR-NNNN` (`AS-NNNN` si es «a salvo») y una prioridad según su tipo, que sube un nivel con C3/C4 sin pasar de 1. | Diseño |
| WL-CEN-04 | MIS-02 | El centro debe responder `OK\|punto\|turno\|radicado` a cada reporte válido y `ERR\|punto\|turno\|motivo` a cada reporte inválido del que conozca punto y turno, a la dirección que lo envió. | Documento 3 |
| WL-CEN-05 | MIS-02 | El centro debe reconocer un reenvío (mismo punto, turno y contenido) y devolver el mismo radicado sin guardarlo otra vez. | Documento 3 |
| WL-CEN-06 | MIS-02 | El centro debe avisar de los turnos faltantes de cada punto. | Diseño |
| WL-CEN-07 | MIS-02 | Un mensaje mal formado, binario o de más de 256 bytes no debe detener el receptor. | Diseño |
| WL-CEN-08 | MIS-03 | El panel debe mostrar los reportes por prioridad y permitir marcarlos como vistos, dejando historial. | Enunciado |
| WL-CEN-09 | MIS-03 | El panel debe mostrar solo los radios conectados en ese momento y su ruta al centro. | Diseño |
| WL-CEN-10 | MIS-03 | El panel debe funcionar sin internet, desde un celular o un computador de la red local del centro. | Diseño |
| WL-CEN-11 | MIS-03 | El panel debe mostrar como texto el contenido recibido, sin ejecutarlo. | Diseño |
| WL-CEN-12 | MIS-02 | Solo debe poder correr un receptor en el UDP 1234; un segundo debe terminar con un mensaje claro. | Diseño |
| WL-CEN-13 | MIS-01 | El software del centro debe usar solo herramientas nativas de Linux y la biblioteca estándar de Python, sin dependencias que instalar. | Diseño |

### 3.4 Subsistema punto de acceso (GT01 «LaNubia»)

| ID | Padre | Requisito | Fuente |
|---|---|---|---|
| WL-PUN-01 | SIS-03 | La Pi debe manejar su radio por la consola UART3 (115200, sin control de flujo): leer el estado, abrir un socket UDP y enviar y leer datagramas. | Enunciado |
| WL-PUN-02 | MIS-02 | El punto debe codificar cada reporte en el formato del Documento 3: ASCII, sin espacios ni separadores extra y en ≤ 180 bytes. | Documento 3 |
| WL-PUN-03 | MIS-03 | El punto debe asignar el código Tn según el organismo y la situación elegidos: Salud → T1, rescates e inundación → T2, incendio y gas → T3, infraestructura → T4, Policía → T7, otro o desconocido → T6. | Tarea T7 |
| WL-PUN-04 | MIS-03 | El nombre de la situación elegida debe viajar al inicio del detalle (`Robo_en_curso:_…`) sin recortarse; si el mensaje no cabe, se recorta la descripción. | Tarea T7 |
| WL-PUN-05 | MIS-02 | El punto debe reenviar el mismo texto hasta recibir `OK`, esperando 1, 2, 4, 8 y luego 10 min entre intentos, sin abandonar nunca el reporte. | Documento 3 |
| WL-PUN-06 | MIS-02 | El punto debe marcar el reporte como confirmado al leer `OK` y como rechazado, sin reintentar, al leer `ERR`; solo cuenta una respuesta al inicio de una línea y de su propio punto. | Documento 3 |
| WL-PUN-07 | MIS-02 | El portal debe aceptar hasta 5 reportes por celular cada 10 min y responder 429 a partir del 6.º; los rechazados por validación no cuentan. | Tarea 3 |
| WL-PUN-08 | MIS-04 | El portal debe rechazar con 422 un reporte con organismo o situación inexistentes, una descripción de menos de 5 caracteres o sin nombre. | Diseño |
| WL-PUN-09 | MIS-03 | El panel de la Pi debe bloquear el inicio de sesión tras 5 fallos en 15 min, por IP y por usuario + IP, y vencer las sesiones a las 12 h. | Tarea 4 |
| WL-PUN-10 | MIS-03 | Sin iniciar sesión, la API del punto solo debe mostrar el estado de entrega de un reporte, nunca su sector, descripción, nombre ni contacto; cada organismo debe ver solo sus reportes y sus estadísticas. | Diseño |
| WL-PUN-11 | SIS-06 | Desde la Wi-Fi del punto solo deben responder DHCP, DNS, HTTP e ICMP, y el firewall debe cargarse antes que el AP. | Tarea 5 |
| WL-PUN-12 | MIS-03 | `/api/health` debe informar el estado del radio, la cola pendiente y el número de clientes conectados al AP. | Tarea 6 |

### 3.5 Valores por definir

| ID | Valor | Propuesta | Decide |
|---|---|---|---|
| TBD-1 | Tiempo máximo de recuperación de la red (SIS-04) | 10 min, el doble de la unión observada | Equipo |
| TBD-2 | Tiempo máximo hasta la confirmación (SIS-07) | 120 s; hoy ~72 s con enlace débil | Equipo |
| TBD-3 | Tiempo máximo de uso por una persona ajena (SIS-09) | 3 min | Equipo |
| TBD-4 | Variable física que se mide o actúa (SIS-12) | Por ejemplo, el voltaje de la batería de un repetidor | Equipo |
| TBD-5 | Pérdida máxima de señal por la carcasa (SIS-14) | 3 dB | Equipo |

### 3.6 Restricciones del sistema

| Restricción | Detalle |
|---|---|
| Longitud de comando | La consola del firmware `nodo_socket` acepta **255 caracteres por comando** (`SL_CLI_INPUT_BUFFER_SIZE = 256`). `wisun socket_write <id> <ipv6> 1234 ` ocupa ~60, así que el reporte se limita a 180 bytes |
| Espacios | La consola separa los argumentos por espacios, así que el punto envía `_` y el centro los convierte en espacios |
| Estabilidad del USB del kit | Si el USB se desconecta, `cpcd` termina con un error de E/S y `wsbrd` cae con él: toda la red se reinicia. No conectar nada a los pines del kit mientras funciona |
| El kit tiene dos roles | El mismo kit es Border Router y programador. Para programar un módulo hay que detener la red y retirar la BRD4270B |
| Otras redes Wi-SUN cercanas | Los radios se unen a la primera red que acepte su nombre y su certificado. Todos deben tener el nombre `WILINK`; un radio recién grabado trae el de ejemplo |
| Radios pegados al kit | El 7-dic, d0df junto al kit (señal de −2 dBm) se autenticó pero no terminó de unirse; al alejarlo (−24 dBm) se unió. No dejar los radios pegados al kit |
| Tiempo de unión | Tras encender o reiniciar `wsbrd`, los radios tardan de 2 a 5 minutos en unirse (EAPOL → DHCPv6 → RPL DAO). Cada reinicio sube la versión de la PAN |
| La red solo existe en el PC del centro | `fd12:3456::/64` se ve solo desde `tun0` en ese PC |
| Banda | 902–928 MHz (plan NA), uso libre. Pendiente revisar la normativa de la ANE |
| Disponibilidad de módulos | No se encontraron módulos WS8858FLS a la venta en tiendas comunes. Se consultó al fabricante |

---

## 4. Parámetros de la red Wi-SUN

| Parámetro | Valor |
|---|---|
| Nombre de la red | `WILINK` (desde el 7-dic; antes, el de ejemplo `Wi-SUN Network`) |
| Dominio / plan de canales / PHY | NA / 1 / 0x02 (FSK, 50 kbps); canal 0 = 902,2 MHz; separación de 200 kHz; 129 canales |
| Prefijo IPv6 | `fd12:3456::/64` (privado) |
| Seguridad | EAP-TLS / 802.1X con los certificados de ejemplo de `wsbrd` + AES-CCM en el aire |
| Pila | 802.15.4g → 802.15.4 con salto de frecuencia → 6LoWPAN → IPv6 → RPL → UDP |
| IPv6 de un radio | `fd12:3456::` + EUI-64 con el bit 0x02 del primer byte invertido (`4c` → `4e`, `b4` → `b6`) |

> Los nodos deben tener **los mismos** nombre de red, dominio, plan de canales y PHY. Si alguno difiere, el nodo nunca encuentra la red.

> Con el nombre y los certificados de ejemplo, un radio puede unirse a **cualquier** red Wi-SUN cercana que también los use. Por eso la red usa un nombre propio, `WILINK`, que se guarda en cada radio. Los certificados siguen siendo los de ejemplo, así que otro Border Router con el mismo nombre aún podría aceptar nuestros radios.

### 4.1 Radios de la red V2

| ID (últimos 4) | Papel | IPv6 |
|---|---|---|
| **2361** | **Centro** (RCP del kit, BRD4270B) | `fd12:3456::b635:22ff:fe98:2361` |
| **d0de** | **Radio del punto de acceso** (con la Raspberry Pi 4) | `fd12:3456::4e97:a1ff:fe68:d0de` |
| **d0df** | **Repetidor 1** | `fd12:3456::4e97:a1ff:fe68:d0df` |
| **d117** | **Repetidor 2** | `fd12:3456::4e97:a1ff:fe68:d117` |

> Los IDs se parecen mucho: **comparar siempre los últimos 4 caracteres** antes de programar o borrar un radio.

---

## 5. Firmware de los radios

| Imagen | Proyecto de Simplicity Studio | Configuración | Dónde va |
|---|---|---|---|
| `wisun_rcp_centro.s37` | `centro_rcp_kit` (plantilla *Wi-SUN – RCP*) | RCP + CPC ECDH, EUSART0 PA08/PA09/PA10/PA00, **921600 con RTS/CTS** (único cambio frente a la plantilla: 115200 → 921600) | Kit del centro (BRD4270B, …2361) |
| `nodo_socket.s37` | `nodo_socket` (plantilla *Wi-SUN – SoC Socket*) | EUSART PA08 TX / PA09 RX, 115200, sin flujo; eco UDP 1234 y TCP 4567; **consola de 256 caracteres** | Punto (d0de) y repetidores (d0df, d117), WS8858FLS |
| `nodo_soc_socket_uart.s37` | `wisun_soc_socket` | Igual, con consola de 128 caracteres | *Histórico:* ya no está grabada en ningún radio |
| `centro_rcp_hat.s37` | `centro_hat_rcp` | RCP + CPC ECDH, PB00/PB01, 115200, sin flujo | *Histórico:* HAT de la Pi 5 (V1, ya no se usa) |

Fuentes, configuración e imágenes: [`Codigo/Firmware_EFR32FG25/`](../Codigo/Firmware_EFR32FG25/).

---

## 6. Diagramas de flujo

### 6.1 Camino de un reporte

```mermaid
sequenceDiagram
    participant U as Ciudadano
    participant P as Pi 4 (portal + cola)
    participant N as Radio del punto (d0de)
    participant R as Repetidor (d0df)
    participant C as PC del centro (wsbrd + centro.py)
    participant B as Panel de Bomberos
    U->>P: Formulario (organismo, situación, sector, nombre, descripción)
    P->>P: Guarda en la cola (PENDIENTE)
    P->>N: wisun socket_write <id> fd12:3456::b635:22ff:fe98:2361 1234 LANUBIA|20|T1|C0|Bloque_Y|Sin_nombre||...
    N-->>R: Datagrama UDP por la malla
    R-->>C: (multisalto RPL, a través del kit RCP)
    C->>C: Validar, radicar CR-0012, priorizar, guardar
    C-->>N: OK|LANUBIA|20|CR-0012
    P->>N: wisun socket_read <id>
    N->>P: OK|LANUBIA|20|CR-0012
    P->>P: Marca el reporte como confirmado (synced) y deja de reenviar
    C->>B: El panel se actualiza al instante, con alerta sonora si es crítico
```

### 6.2 Cómo se une un nodo

```mermaid
sequenceDiagram
    participant N as Nodo
    participant K as RCP (kit)
    participant W as wsbrd (PC)
    W->>K: Anunciar la red
    K-->>N: Anuncios de PAN
    N->>K: EAPOL / EAP-TLS
    K->>W: (reenvía)
    W->>W: Valida el certificado
    W-->>N: Llaves de grupo (GTK)
    N->>W: Solicitud DHCPv6
    W-->>N: IPv6 fd12:3456::…
    N->>W: RPL DAO ("mi padre es X")
    W->>W: Actualiza la topología
    Note over N,W: Unido: ya responde a ping desde el PC
```

### 6.3 Procesamiento en el centro

```mermaid
flowchart TD
    A["Datagrama UDP en el puerto 1234"] --> B{"¿Formato completo (|) o corto (;)?"}
    B -- No --> L["Guardar en mensajes libres<br/>(sin respuesta)"]
    B -- Sí --> V{"¿Campos válidos?"}
    V -- No --> E["Responder ERR|punto|turno|motivo<br/>y guardar en mensajes libres"]
    V -- Sí --> D{"¿Mismo punto + turno + contenido ya guardado?"}
    D -- Sí --> O1["Duplicado: responder OK con el mismo radicado"]
    D -- No --> T{"¿Turno repetido con otro contenido?"}
    T -- Sí --> N1["Reporte nuevo con aviso 'turno repetido'"]
    T -- No --> N2["Reporte nuevo"]
    N1 --> G["Asignar CR-NNNN y prioridad<br/>guardar en SQLite"]
    N2 --> G
    G --> F{"¿Faltan turnos intermedios?"}
    F -- Sí --> W["Aviso de turno faltante"]
    F -- No --> OK["Responder OK|punto|turno|CR-NNNN"]
    W --> OK
```

### 6.4 Arranque y apagado del centro

```mermaid
flowchart TD
    A["Conectar el kit por USB al PC"] --> S["sudo systemctl start wisun-borderrouter"]
    S --> B["Servicio cpcd<br/>(abre el puerto del kit, enlace cifrado con el RCP)"]
    B --> C{"Versión CPC/APP del radio"}
    C --> D["Servicio wisun-borderrouter: wsbrd<br/>(anuncia la PAN, crea tun0)"]
    D --> E{"Wi-SUN Border Router is ready"}
    E --> F["python3 centro.py: UDP 1234 + panel :8080"]
    F --> G["Los radios se unen en 2–5 min<br/>EAPOL → DHCPv6 → RPL DAO"]
    G --> H["Apagado en orden inverso: Ctrl+C en centro.py,<br/>luego sudo systemctl stop wisun-borderrouter cpcd"]
```

> Pendiente: diagramas del bring-up y del factory reset cuando estén definidos.
