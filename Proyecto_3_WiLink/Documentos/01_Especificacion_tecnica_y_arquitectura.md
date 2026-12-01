# Documento 1 — Especificación técnica y arquitectura del sistema

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026
Integrantes y roles: ver [Documento 4](04_Declaracion_participacion.md).

**Contenido:** [1. Descripción](#1-descripción-del-sistema) · [2. Decisiones de diseño](#2-decisiones-de-diseño) · [3. Requerimientos](#3-requerimientos-y-restricciones) · [4. Parámetros de la red](#4-parámetros-de-la-red-wi-sun) · [5. Firmware](#5-firmware-de-los-radios) · [6. Diagramas de flujo](#6-diagramas-de-flujo)

---

## 1. Descripción del sistema

WiLink es una red de comunicación de emergencia que no depende de la red eléctrica, de la red celular ni de internet. Los ciudadanos piden ayuda por Wi-Fi en **puntos de encuentro**. Cada reporte viaja por una **malla Wi-SUN** (IEEE 802.15.4g, 902–928 MHz) montada en los postes del alumbrado público hasta un **centro de recepción** en la Estación de Bomberos Fundadores de Manizales, donde se atiende desde un panel web.

El contexto del diseño es el escenario del sismo de magnitud 7,4 del 10 de agosto de 2026 en Manizales, con 211 heridos y caída de la energía, del celular y de internet. Se eligió la Estación Fundadores porque es la central de comunicaciones 24/7 de Bomberos y aloja el sistema de alerta temprana del Nevado del Ruiz.

### 1.1 Alcance

- **Incluido:** centro de recepción (Pi 5 + HAT Wi-SUN como Border Router), punto de acceso (Pi 4 + radio SoC Socket), repetidores (radio SoC Socket con batería), protocolo de reportes punto ↔ centro, panel web de Bomberos y Wi-Fi propio del centro.
- **No incluido en esta versión:** mediciones de alcance, potencia de transmisión, cobertura, throughput y consumo; certificados propios (se usan los de ejemplo de `wsbrd`); alimentación solar de los nodos.
- **Piloto planteado:** UNAL sede La Nubia y luego el barrio La Enea (46 nodos solares en postes y 9 puntos, 5 de recepción y 4 de acceso, por ≈ $15 millones).

### 1.2 Diagrama de bloques del sistema

```mermaid
flowchart LR
    subgraph PUNTO["Punto de encuentro (parque La Enea)"]
        CEL["📱 Ciudadano"] -- Wi-Fi --> PORTAL["Raspberry Pi 4<br/>portal cautivo 192.168.4.1<br/>cola SQLite"]
        PORTAL -- "UART3 · 115200 · sin RTS/CTS<br/>comandos de consola" --> NP["EFR32FG25 d0df<br/>SoC Socket"]
    end
    subgraph MALLA["Malla Wi-SUN (postes)"]
        NR["EFR32FG25 d0e1<br/>SoC Socket (repetidor)"]
    end
    subgraph CENTRO["Centro de recepción (Bomberos Fundadores)"]
        HAT["HAT Wi-SUN ca11<br/>EFR32FG25 RCP"] -- "UART4 (GPIO12/13) · 115200<br/>CPC cifrado ECDH" --> CPCD["cpcd"]
        CPCD --> WSBRD["wsbrd<br/>Border Router · tun0"]
        WSBRD -- "UDP 1234" --> APP["centro.py<br/>receptor + SQLite + panel :8080"]
        APP --> AP["Wi-Fi BOMBEROS-CENTRO<br/>10.42.0.1"]
    end
    NP -. "915 MHz" .-> NR
    NR -. "915 MHz" .-> HAT
    NP -. "915 MHz (1 salto)" .-> HAT
    AP --> PANEL["💻📱 Panel de Bomberos"]
```

### 1.3 Papel de cada pieza

| Pieza | Función |
|---|---|
| **Radio RCP de la HAT** | Solo radio: transmite, recibe, salta de canal y cifra en el aire. No toma decisiones de red |
| **cpcd** | Enlace seguro Pi ↔ radio, cifrado con la clave de vinculación ECDH |
| **wsbrd** | Jefe de la red: anuncia la PAN, autentica con certificados, reparte IPv6 (DHCPv6), arma las rutas (RPL) y crea la interfaz `tun0` |
| **centro.py** | Recibe los reportes (UDP 1234), los valida, los guarda (SQLite), responde OK/ERR y sirve el panel |
| **Silent Smart SoC Socket** | Nodo autónomo: se une solo, enruta (repetidor), tiene servidor UDP 1234 (eco) y TCP 4567, y consola de comandos |
| **Pi 4 del punto** | Wi-Fi + portal + cola. Le dicta los reportes a su radio por la consola UART |
| **BRD4002A** | Herramienta de taller para grabar los firmware. No forma parte de la red |

### 1.4 Conexiones

**Centro: Raspberry Pi 5 ↔ HAT Wi-SUN.** La serigrafía de la HAT sugiere GPIO14/15, pero el barrido de pines (ver [Documento 2](02_Matriz_verificacion_y_plan_de_pruebas.md)) demostró que la UART está en GPIO12/13 y que la HAT **no tiene RTS/CTS**:

| Raspberry Pi 5 | Radio EFR32FG25 (HAT) | Función |
|---|---|---|
| GPIO12 (TXD4) | PB01 | RX del radio |
| GPIO13 (RXD4) | PB00 | TX del radio |
| `dtoverlay=uart4-pi5` | — | Crea `/dev/ttyAMA4` |

Para grabar la HAT se usa su conector SWD propio hacia el BRD4002A: GND, DIO → F0, CLK → F1 y NRST → F4.

**Punto: Raspberry Pi 4 ↔ módulo Silent Smart** (`dtoverlay=uart3` → `/dev/ttyAMA3`):

| Módulo | Raspberry Pi 4 | Función |
|---|---|---|
| PA08 (TX) | Pin 29 (GPIO5, RXD3) | Radio → Pi |
| PA09 (RX) | Pin 7 (GPIO4, TXD3) | Pi → radio |
| 3V6 | Pin 1 (3,3 V) | Alimentación |
| IOVDD | Pin 17 (3,3 V) | Alimentación de E/S |
| GND | Pin 6 | Tierra |

> **Nunca conectar 5 V al módulo.** No se usan RTS/CTS.

**Programación de un módulo suelto con el BRD4002A:** VDD → VRF, GND → GND, CLK → F1, DIO → F0, NRST → F4. Para la consola por VCOM, además: PA08 → F6, PA09 → F7, PA10 → F9 (CTS), PA00 → F8 (RTS) y el puente VMCU → F5.

> Pendiente: circuito en Fritzing o foto anotada de cada montaje ([Imagenes/](../Imagenes/)).

---

## 2. Decisiones de diseño

### 2.1 Wi-SUN frente a otras tecnologías

Wi-SUN FAN es una malla IPv6 estándar pensada para redes de servicios públicos en postes (alumbrado, medidores). Cada nodo enruta los mensajes de los demás, y la red se reorganiza sola si un nodo cae. Frente a **LoRaWAN**, que usa topología en estrella con *gateways* y un servidor de red, Wi-SUN no necesita infraestructura adicional ni internet, permite comunicación en los dos sentidos (necesaria para confirmar cada reporte) y tiene más ancho de banda (50 kbps o más). La banda de 902–928 MHz es de uso libre en Colombia. *Pendiente: revisar la normativa de la ANE.*

### 2.2 Un solo Border Router

Solo el centro es Border Router. Si los puntos de acceso también lo fueran, cada uno crearía **otra red (otra PAN)** y los reportes no llegarían al centro. Por eso los puntos y los repetidores usan el firmware **SoC Socket**, que se une a la red de otro.

### 2.3 RCP + Linux en el centro, SoC en los nodos

- **Centro (RCP):** la pila de red completa (`wsbrd`) corre en Linux, y el radio solo transmite y recibe. Es la arquitectura que Silicon Labs recomienda para producción. El *Border Router SoC* probado en octubre (todo dentro del chip) es una demostración que no escala.
- **Nodos (SoC Socket):** toda la pila corre en el chip, así que el radio funciona solo con una batería. La Pi del punto le habla por la consola de texto.

### 2.4 Enlace cifrado CPC

El protocolo CPC de Silicon Labs, con seguridad **ECDH**, cifra el enlace UART entre la Pi y el radio RCP. En `main.c` se sobrescribió `sl_cpc_security_on_unbind_request` para permitir desvincular solo si el enlace está cifrado.

### 2.5 Firmware RCP específico para la HAT

El RCP original (921600 baudios con RTS/CTS en PA08/PA09/PA10/PA00) no funciona en la HAT, porque la HAT solo cablea PB00/PB01. Se creó `centro_rcp_hat`: TX = PB00, RX = PB01, **115200 sin control de flujo** y `SL_CPC_RX_BUFFER_MAX_COUNT = 6`. Sin control de flujo, el driver CPC exige más de 2 buffers RX.

### 2.6 UDP y no CoAP

La primera versión del centro usó **CoAP** (`aiocoap`). El equipo la cambió por **UDP plano** al puerto 1234, porque la consola del SoC Socket envía datagramas UDP directamente (`wisun socket_write`) y CoAP habría exigido otra capa en el punto.

### 2.7 Lenguaje del software del centro

El centro está escrito en **Python 3, solo con la biblioteca estándar** (sin dependencias que instalar). *Pendiente: justificar frente a la recomendación del enunciado de preferir lenguajes compilados, o portar los componentes críticos a C.*

### 2.8 Formato de los reportes alineado a CAP 1.2

Los campos de la base de datos siguen el *Common Alerting Protocol* 1.2 (categoría, urgencia y ubicación), para facilitar una exportación futura a sistemas de despacho reales.

---

## 3. Requerimientos y restricciones

### 3.1 Requerimientos funcionales

| ID | Requerimiento |
|---|---|
| RF-01 | El centro debe formar una red Wi-SUN y autenticar los radios que se unen (EAPOL / 802.1X) |
| RF-02 | La Pi 5 debe comunicarse con su radio por UART con un enlace cifrado (CPC + ECDH) |
| RF-03 | La Pi 4 del punto debe comunicarse con su radio por UART mediante la consola de comandos |
| RF-04 | Un reporte enviado desde el punto debe llegar al centro, ya sea directo o a través de repetidores (multisalto) |
| RF-05 | El centro debe validar cada reporte, asignarle un radicado `CR-NNNN` y una prioridad, y guardarlo |
| RF-06 | El centro debe confirmar cada reporte (`OK\|punto\|turno\|CR-NNNN`) para que el punto deje de reenviarlo |
| RF-07 | El centro debe reconocer los reenvíos (duplicados) y avisar de turnos faltantes |
| RF-08 | El panel web debe mostrar los reportes por prioridad y permitir cambiar su estado de atención |
| RF-09 | El panel debe mostrar los radios conectados en ese momento y su ruta al centro |
| RF-10 | El centro debe ofrecer su propio Wi-Fi para usar el panel sin infraestructura externa |
| RF-11 | **Bring-up:** el sistema debe tener un procedimiento de configuración inicial documentado en un manual de usuario. *Por definir* |
| RF-12 | **Factory reset:** debe existir un mecanismo para volver al estado de bring-up. *Por definir* |
| RF-13 | **Sensado o actuación** de al menos una variable física. *Por definir* |
| RF-14 | **Instrumentación soft:** monitoreo de memoria, CPU, acceso a periféricos y uso del canal de red (bytes de entrada y salida, puertos en uso). *Por definir* |

### 3.2 Requerimientos no funcionales

| ID | Requerimiento |
|---|---|
| RNF-01 | Funcionar sin internet, sin red celular y sin infraestructura externa |
| RNF-02 | Arranque autónomo del centro al encender (servicios `systemd` en orden y con reinicio automático) |
| RNF-03 | Que lo usen personas no expertas: el formulario del punto con códigos simples y el panel de Bomberos sin pasos técnicos |
| RNF-04 | Que el panel funcione en celular y en computador, y que escape el texto recibido (sin ejecutar código de un reporte) |
| RNF-05 | Recuperarse sola si un nodo de la malla se cae |
| RNF-06 | Usar pocos recursos en la SBC, con herramientas nativas y pocas capas de abstracción |

### 3.3 Restricciones del sistema

| Restricción | Detalle |
|---|---|
| Longitud de comando | La consola del SoC Socket acepta **127 caracteres por comando** (`SL_CLI_INPUT_BUFFER_SIZE = 128`); quedan ~68 para el texto del reporte |
| Espacios | La consola separa los argumentos por espacios, así que el punto envía `_` y el centro los convierte en espacios |
| HAT sin RTS/CTS | El enlace del centro va a 115200 baudios sin control de flujo |
| Tiempo de unión | Tras encender o reiniciar `wsbrd`, los radios tardan de 2 a 5 minutos en unirse (EAPOL → DHCPv6 → RPL DAO) |
| La red solo existe en la Pi 5 | La red Wi-SUN se ve solo desde `tun0` en la Pi 5. Desde otro equipo, `fd12:3456::/64` es inaccesible |
| Banda | 902–928 MHz (plan NA), uso libre. Pendiente revisar la normativa de la ANE |
| Disponibilidad de módulos | No se encontraron módulos WS8858FLS / WS8855FLS ni la HAT a la venta. Se consultó al fabricante |

---

## 4. Parámetros de la red Wi-SUN

| Parámetro | Valor |
|---|---|
| Nombre de la red | `Wi-SUN Network` |
| Dominio / plan de canales / PHY | NA / 1 / 0x02 (FSK, 50 kbps); canal 0 = 902,2 MHz; separación de 200 kHz; 129 canales |
| Prefijo IPv6 | `fd12:3456::/64` (privado) |
| Seguridad | EAPOL / 802.1X con los certificados de ejemplo de `wsbrd` + AES en el aire |
| Pila | 802.15.4g → 802.15.4 con salto de frecuencia → 6LoWPAN → IPv6 → RPL → UDP |
| IPv6 de un radio | `fd12:3456::` + EUI-64 con el bit 0x02 del primer byte invertido (`4c` → `4e`, `d8` → `da`) |

### 4.1 Radios

| EUI-64 | Papel | IPv6 |
|---|---|---|
| `d87a3bfffe3dca11` | **Centro** (HAT de la Pi 5, RCP) | `fd12:3456::da7a:3bff:fe3d:ca11` |
| `4c97a1fffe68d0df` | **Punto de acceso** (SoC Socket, con la Pi 4) | `fd12:3456::4e97:a1ff:fe68:d0df` |
| `4c97a1fffe68d0e1` | **Repetidor** (SoC Socket, solo) | `fd12:3456::4e97:a1ff:fe68:d0e1` |
| `4c97a1fffe68d0dc` | Repetidor anterior (SoC Socket) | `fd12:3456::4e97:a1ff:fe68:d0dc` |
| `4c97a1fffe68d0f4` | Nodo de pruebas (SoC Socket) | `fd12:3456::4e97:a1ff:fe68:d0f4` |
| `4c97a1fffe68d0de`, `…d069` | Nodos de pruebas (SoC Empty, consola RTT) | — |

---

## 5. Firmware de los radios

| Imagen | Proyecto de Simplicity Studio | Configuración | Dónde va |
|---|---|---|---|
| `centro_rcp_hat.s37` | `centro_hat_rcp` | RCP + CPC ECDH, TX PB00 / RX PB01, 115200, sin RTS/CTS, `SL_CPC_RX_BUFFER_MAX_COUNT = 6` | HAT de la Pi 5 |
| `nodo_soc_socket_uart.s37` | `wisun_soc_socket` | SoC Socket, EUSART PA08 TX / PA09 RX, 115200, sin flujo; UDP 1234 (eco), TCP 4567; CLI de 128 bytes | Punto y repetidores |
| `centro_rcp_cpc.s37` | `micromu_wisun_rcp_2` | RCP + CPC ECDH, PA08/PA09/PA10/PA00, 921600 con RTS/CTS | RCP del PC con el BRD4002A (no sirve en la HAT) |
| `nodo_soc_empty_rtt.s37` | `wisun_node` | SoC Empty, consola RTT | Nodos de prueba |

Fuentes y configuración: [`Codigo/Firmware_EFR32FG25/`](../Codigo/Firmware_EFR32FG25/) *(pendiente de subir)*.

---

## 6. Diagramas de flujo

### 6.1 Camino de un reporte

```mermaid
sequenceDiagram
    participant U as Ciudadano
    participant P as Pi 4 (portal + cola)
    participant N as Radio del punto (SoC Socket)
    participant R as Repetidor
    participant C as Pi 5 (wsbrd + centro.py)
    participant B as Panel de Bomberos
    U->>P: Formulario (T, C, S, nombre, referencia, detalle)
    P->>P: Guarda en la cola (PENDIENTE)
    P->>N: wisun socket_write <id> <ipv6 centro> 1234 ENEA|20|T1|C2|S1|...
    N-->>R: Datagrama UDP por la malla
    R-->>C: (multisalto RPL)
    C->>C: Validar, radicar CR-0012, priorizar, guardar
    C-->>N: OK|ENEA|20|CR-0012
    P->>N: wisun socket_read <id>
    N->>P: OK|ENEA|20|CR-0012
    P->>P: Marca CONFIRMADO y deja de reenviar
    C->>B: El panel se actualiza (cada 5 s) con alerta sonora si es crítico
```

### 6.2 Procesamiento en el centro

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

### 6.3 Arranque del centro

```mermaid
flowchart TD
    A["Encender la Pi 5"] --> B["cpcd: abre /dev/ttyAMA4<br/>y negocia el enlace cifrado con el RCP"]
    B --> C{"Daemon startup was successful"}
    C --> D["wsbrd: anuncia la PAN<br/>y crea tun0"]
    D --> E{"Wi-SUN Border Router is ready"}
    E --> F["centro.py: UDP 1234 + panel :8080"]
    F --> G["Los radios se unen en 2–5 min<br/>EAPOL → DHCPv6 → RPL DAO"]
```

> Pendiente: diagramas del bring-up y del factory reset cuando estén definidos.
