# Código fuente — Proyecto 3: WiLink

Esta carpeta tiene todo el software de la red WiLink: el firmware de los radios, el programa del centro de mando, la configuración del PC del centro y los scripts para revisar la red. Este documento explica **qué es cada código, para qué sirve y qué papel cumple en la red**.

## 1. Dónde corre cada código

```mermaid
flowchart LR
    subgraph PUNTO["Punto de encuentro (GT01 LaNubia)"]
        CEL["📱 Celular"] -- Wi-Fi --> PI["Raspberry Pi 4<br/><i>Punto_Acceso_RPi4/</i>"]
        PI -- "UART3 · consola" --> NP["Radio WS8858FLS<br/><b>nodo_socket</b>"]
    end
    subgraph POSTES["Postes"]
        NR["Repetidor WS8858FLS<br/><b>nodo_socket</b>"]
    end
    subgraph CENTRO["Centro de mando (PC con Linux)"]
        KIT["Kit FG25-PK6011A<br/><b>centro_rcp_kit</b>"] -- "USB · CPC cifrado<br/><i>cpcd.conf, cpcd.service</i>" --> CPCD["cpcd"]
        CPCD --> WSBRD["wsbrd<br/><i>wsbrd.conf, wilink.conf</i>"]
        WSBRD -- "tun0 (IPv6)" --> CENTROPY["<b>Centro_PC/</b><br/>centro.py"]
        WSBRD -. "D-Bus" .-> SCR["<b>Scripts/</b><br/>wisun_nodos.py, revisar.sh…"]
        CENTROPY --> PANEL["💻 Panel web :8080<br/><b>Centro_PC/web/</b>"]
    end
    NP -. "Wi-SUN 915 MHz" .-> NR
    NR -. "Wi-SUN 915 MHz" .-> KIT
    NP -. "1 salto" .-> KIT
```

| Carpeta | Corre en | Papel en la red |
|---|---|---|
| [`Firmware_EFR32FG25/centro_rcp_kit/`](Firmware_EFR32FG25/centro_rcp_kit/) | Radio del kit del centro (BRD4270B) | La **antena del centro**: transmite y recibe por radio, pero no toma decisiones |
| [`Firmware_EFR32FG25/nodo_socket/`](Firmware_EFR32FG25/nodo_socket/) | Módulos WS8858FLS (punto y repetidores) | Los **nodos de la malla**: se unen solos, retransmiten a los demás y llevan los reportes |
| [`Configuracion/`](Configuracion/) | PC del centro | **Arranca la red**: conecta el PC con su radio (`cpcd`) y crea la red Wi-SUN (`wsbrd`) |
| [`Centro_PC/`](Centro_PC/) | PC del centro | **Recibe y atiende** los reportes: los valida, los guarda, responde al punto y los muestra a Bomberos |
| [`Scripts/`](Scripts/) | PC del centro | **Revisa y mide** la red: qué radios hay, cuánto tardan en unirse, alcance |
| [`Punto_Acceso_RPi4/`](Punto_Acceso_RPi4/) | Raspberry Pi 4 | Portal del ciudadano, cola de envío, configuración del sistema y pruebas |

## 2. Recorrido de un reporte por el código

1. El ciudadano llena el formulario en la Raspberry Pi 4 del punto ([`Punto_Acceso_RPi4/`](Punto_Acceso_RPi4/)).
2. La Pi escribe por UART en la consola de su radio: `wisun socket_write … LANUBIA|7|T2|C0|…`. El firmware **`nodo_socket`** lo convierte en un datagrama UDP/IPv6.
3. El datagrama salta por la malla. Cada **`nodo_socket`** que está en el camino lo retransmite (enrutamiento RPL).
4. El radio del kit, con **`centro_rcp_kit`**, lo recibe y lo pasa al PC por USB, cifrado con CPC.
5. **`cpcd`** lo descifra y **`wsbrd`** lo convierte en un paquete IPv6 normal en la interfaz `tun0`. Ambos se configuran con los archivos de [`Configuracion/`](Configuracion/).
6. **`centro.py`** lo recibe en el puerto UDP 1234. `formato.py` lo interpreta, `almacen.py` lo guarda (o detecta que es duplicado) y `receptor.py` le responde al punto `OK|LANUBIA|7|CR-0007`.
7. La respuesta hace el camino inverso hasta la Pi, que marca el reporte como confirmado y deja de reenviarlo.
8. El panel (**`web/`**) se actualiza al instante y avisa a Bomberos con sonido.

---

## 3. Firmware de los radios — [`Firmware_EFR32FG25/`](Firmware_EFR32FG25/)

Proyectos de **Simplicity Studio 6** (Simplicity SDK 2026.6.2) para el chip **EFR32FG25** de Silicon Labs. Se crearon con las plantillas oficiales de Silicon Labs: lo que define el comportamiento son los **componentes** elegidos en el `.slcp` y unos pocos valores cambiados en `config/`. El código C propio es mínimo.

### 3.1 `centro_rcp_kit/` — el radio del centro (RCP)

**Qué es:** firmware *Wi-SUN RCP* (*Radio Co-Processor*) para la radio board BRD4270B del kit FG25-PK6011A.

**Papel en la red:** es un "radio sin cerebro". Solo se encarga de las capas bajas de IEEE 802.15.4g:
- modula y demodula a 902–928 MHz (FSK, 50 kbps);
- salta de canal (FHSS), escucha antes de transmitir (CSMA-CA) y maneja los ACK y los reintentos;
- cifra y descifra cada trama con AES-CCM.

Todo lo demás (autenticación, direcciones IPv6, rutas) lo hace `wsbrd` en el PC. El radio le entrega las tramas por USB usando el protocolo **CPC** cifrado (ECDH).

| Archivo | Para qué sirve |
|---|---|
| `wisun_rcp_centro.slcp` | Lista de componentes: `wisun_rcp_app`, `cpc_secondary`, `cpc_security_secondary` (cifrado del enlace), driver UART EUSART por el VCOM del kit, placa `brd4002a` + `brd4270b` |
| `main.c` | Arranque estándar de la plantilla: inicializa el sistema y entrega el control al RCP |
| `config/sl_cpc_drv_uart_eusart_vcom_config.h` | **Cambio propio:** UART a **921600 baudios con RTS/CTS** (la plantilla trae 115200) |
| `config/sl_cpc_security_config.h` | Seguridad de CPC (vinculación ECDH con el PC) |
| `config/*.h` (resto) | Configuración de cada componente (relojes, FreeRTOS, potencia del radio, memoria…) con los valores de la plantilla |
| `wisun_rcp_centro.pintool` / `.slps` | Asignación de pines y archivo de proyecto de Simplicity Studio |
| `readme.md` | Qué es este firmware, qué se cambió y cómo grabarlo |

### 3.2 `nodo_socket/` — el radio del punto y de los repetidores (SoC Socket)

**Qué es:** firmware *Wi-SUN SoC Socket* para los módulos WS8858FLS. Aquí **toda la pila Wi-SUN corre en el chip**, así que el radio funciona solo, con batería, sin un computador.

**Papel en la red:**
- **Se une solo** a la red del centro: busca la PAN, se autentica (EAP-TLS), pide su IPv6 (DHCPv6) y se registra en el árbol RPL.
- **Enruta**: es un nodo FFN, así que retransmite los paquetes de los demás. Por eso el mismo firmware sirve como **repetidor** en un poste.
- **Ofrece una consola de texto** por UART (115200, PA08/PA09). Con ella la Raspberry Pi del punto abre sockets y envía o lee datagramas (`wisun udp_client`, `socket_write`, `socket_read`).
- Tiene un servidor UDP de eco en el **1234** y uno TCP en el **4567**, útiles para probar la red desde el centro.

| Archivo | Para qué sirve |
|---|---|
| `nodo_socket.slcp` | Componentes: `wisun_stack` (FFN y LFN), `sl_wisun_cli` (consola), clientes y servidores UDP/TCP, `sl_wisun_ping`, `iostream_eusart` (UART), `nvm3` (guarda la configuración en flash), FreeRTOS |
| `main.c` | Arranque del sistema |
| `app_init.c` | Crea la tarea principal y registra las funciones que reaccionan a los eventos de Wi-SUN (conectado, llegaron datos, datos enviados) |
| `app.c` | Tarea principal: se conecta a la red, espera a estar unido y después atiende los eventos |
| `app_custom_callback.c/.h` | Puntos de extensión para eventos (hoy vacíos: toda la lógica la hace la consola) |
| `sl_wisun_regdb.c` | Base de datos regional de Wi-SUN (dominios, planes de canales, PHY) |
| `config/sl_cli_config.h` | **Cambio propio:** consola de **256 caracteres** por comando (la plantilla trae 128). Así caben reportes más largos |
| `config/sl_iostream_eusart_vcom_config.h` | UART de la consola: 115200, TX = PA08, RX = PA09, sin control de flujo |
| `config/sl_wisun_udp_server_config.h`, `sl_wisun_tcp_server_config.h` | Puertos de eco 1234 (UDP) y 4567 (TCP) |
| `config/wisun/wisun_settings.wisunconf` | Parámetros de la red: nombre `WILINK` (desde el 8-dic; la plantilla trae `Wi-SUN Network`, ver [`Configuracion/`](Configuracion/README.md#nombre-de-la-red-wilink)), tipo de dispositivo (router), PHY 0x02, y el certificado y la llave del nodo para EAP-TLS. **Deben coincidir con `wsbrd.conf`**, o el nodo nunca entra a la red. La llave y el certificado son los **de ejemplo públicos de Silicon Labs** ("Wi-SUN Demo Device", los mismos de `wisun-br-linux/examples/node_key.pem`): sirven para el laboratorio, no para un despliegue real |
| `config/*.h` (resto) | Configuración de cada componente con los valores de la plantilla |

### 3.3 `imagenes/` — firmwares listos para grabar

Archivos `.s37` que se graban con Simplicity Commander sin tener que compilar ([INSTALACION.md, sección 2](../INSTALACION.md#2-firmware-de-los-radios)).

| Imagen | Va en | Nota |
|---|---|---|
| `wisun_rcp_centro.s37` | Kit del centro (ID …2361) | Compilada de `centro_rcp_kit/` (4-dic-2026) |
| `nodo_socket.s37` | Punto y repetidores | Compilada de `nodo_socket/` (8-dic-2026), consola de 256 caracteres y red `WILINK` por defecto |
| `nodo_soc_socket_uart.s37` | — | *Histórico* (20-nov-2026), consola de 128 caracteres. Ya no está grabada en ningún radio |
| `centro_rcp_hat.s37` | — | *Histórico* (arquitectura V1 con la HAT de la Raspberry Pi 5, ya no se usa) |
| `SHA256SUMS` | — | Huellas para comprobar que la imagen no cambió: `sha256sum -c SHA256SUMS` |

---

## 4. Configuración del centro — [`Configuracion/`](Configuracion/)

Archivos que convierten el PC con Linux en el **Border Router** de la red. No son programas propios: configuran dos programas de Silicon Labs escritos en C, `cpcd` y `wsbrd`.

| Archivo | Programa | Papel en la red |
|---|---|---|
| `cpcd.conf` | **cpcd** (CPC daemon) | Abre el USB del kit (ruta fija `/dev/serial/by-id/…`) a 921600 con RTS/CTS y **cifra el enlace** PC ↔ radio con la clave de vinculación ECDH. Ofrece la instancia `cpcd_0` |
| `wsbrd.conf` | **wsbrd** (Wi-SUN Border Router) | Es **el cerebro de la red**: anuncia la PAN (nombre `WILINK`, dominio NA, plan 1, PHY 0x02), **autentica** los nodos con EAP-TLS y les entrega las llaves, **reparte las IPv6** (`fd12:3456::/64`) y es la **raíz del árbol de rutas RPL**. Crea la interfaz `tun0`, por la que el PC ve la red como una red IPv6 más |
| `cpcd.service` | systemd | Arranca `cpcd` como servicio. Queda atado al USB del kit: si se desconecta, cpcd se detiene limpio |
| `wisun-borderrouter.service.d/wilink.conf` | systemd | Complemento del servicio oficial de wsbrd: lo hace **depender de cpcd** (primero cpcd, luego wsbrd) y espera 5 s entre reintentos |

Con esto, toda la red se levanta con `sudo systemctl start wisun-borderrouter`.

---

## 5. Centro de recepción — [`Centro_PC/`](Centro_PC/)

Programa en **Python 3, solo con la biblioteca estándar** (no hay que instalar nada). Es la **aplicación** de la red: lo que le da sentido a la malla para Bomberos.

| Archivo | Qué hace | Papel en la red |
|---|---|---|
| `centro.py` | **Programa principal.** En un solo proceso levanta el receptor UDP (puerto 1234) y el servidor web del panel (puerto 8080). Expone la API `/api/estado`, `/api/red`, `/api/salud` (kit conectado, cpcd, wsbrd y `tun0`, para los avisos de falla del panel) y `/api/eventos`, que avisa al panel en vivo con *Server-Sent Events*, y `POST /api/reportes/<n>/estado` para marcar un reporte como visto. PIN opcional (`--pin`) | Punto de llegada de todos los reportes y puerta de entrada de Bomberos |
| `receptor.py` | Escucha en UDP 1234 por IPv6 (`tun0`). Por cada datagrama: lo interpreta, lo guarda y **responde al punto** `OK\|punto\|turno\|CR-NNNN` (o `ERR\|…` si está mal formado). Avisa de turnos faltantes. No deja abrir dos receptores en el mismo puerto | La **confirmación** que hace que el punto deje de reenviar: es la base de la confiabilidad de extremo a extremo |
| `formato.py` | Define los **formatos aceptados**: completo `PUNTO\|turno\|Tn\|Cn\|Sn\|nombre\|referencia\|detalle`, corto `tipo;punto;turno;ubicacion;nombre` y mensaje libre. Traduce los códigos (T1–T7 situación, C0–C4 cantidad, S1–S5 sector), convierte `_` en espacio, calcula la **prioridad** (1 = rescate/salud/incendio … 4 = a salvo; C3/C4 suben un nivel) y genera los radicados `CR-0001` | El **"idioma"** común entre el punto y el centro |
| `almacen.py` | Base **SQLite** (`reportes.db`) con las tablas `reportes`, `a_salvo`, `mensajes_libres`, `historial` y `secuencia`. Aplica la **regla de duplicados**: mismo punto + turno + contenido = duplicado, y se responde con el mismo radicado. Detecta **huecos** en los turnos ("falta el 8") y migra bases de la versión anterior | La **memoria** del centro: ningún reporte se pierde ni se cuenta dos veces aunque el punto lo reenvíe |
| `red.py` | Lee de `wsbrd` por **D-Bus** los radios conocidos y el árbol de rutas RPL. Calcula la IPv6 de cada uno, su padre, los saltos al centro y la señal, y les hace **ping cada 60 s** para mostrar solo los que están en línea | El **estado de la malla** que ve Bomberos en el panel |
| `web/index.html`, `app.js`, `app.css` | **Panel de Bomberos**: emergencias *sin ver* ordenadas por prioridad (en rojo si llevan más de 5 min), *ya vistas*, personas a salvo, radios en la red y otros mensajes. Se actualiza en vivo y suena con los críticos | La **interfaz gráfica** del sistema para quien atiende |
| `web/fonts/` | Fuente Ubuntu Sans y su licencia, para que el panel se vea igual **sin internet** | — |
| `herramientas/ver.py` | Muestra en la terminal lo guardado (emergencias activas, a salvo, faltantes, mensajes) | Consulta rápida sin navegador |
| `tests/` | **Pruebas automáticas** (54, sin radios y con base temporal): formato, almacén, receptor y estado del panel. `python3 -m unittest discover -s tests` | Comprobar el centro sin hardware (UT-SW-07 de la matriz) |
| `herramientas/probar.py` | **Simula un punto de acceso**: envía mensajes de prueba (válidos, duplicados, con errores) al centro y muestra la respuesta | Probar el centro **sin radios** (pruebas UT-SW de la matriz) |

**Uso** (sin `sudo`: los puertos 1234 y 8080 no lo necesitan, y con `sudo` la base quedaría a nombre del administrador):
```bash
python3 centro.py                    # UDP 1234 + panel en http://localhost:8080
python3 centro.py --pin 4321         # el panel pide un PIN
python3 herramientas/probar.py                    # prueba local, sin radios
python3 herramientas/ver.py [--todos]
```

---

## 6. Scripts del centro — [`Scripts/`](Scripts/)

Herramientas para **operar y medir** la red desde el PC del centro. Leen el estado de `wsbrd` por D-Bus (`busctl`) o por su registro (`journalctl`).

| Script | Qué hace | Para qué sirve en la red |
|---|---|---|
| `wisun_nodos.py` | Lista los radios: nombre, ID, papel (centro, router, LFN), si está autenticado, ruta al centro ("directo" o "vía Repetidor 1"), saltos, señal (RSL), ping e IPv6. `--todos` incluye los que no responden; `--sin-ping` es más rápido | Ver **quién está en la red y por dónde se conecta** (pruebas IT-01, IT-02 e IT-05) |
| `revisar.sh` | Revisión de un vistazo: servicios `cpcd` y `wisun-borderrouter` activos, `tun0` con IPv6, alguien escuchando en UDP 1234, panel respondiendo en 8080 y lista de radios. Solo consulta, no cambia nada | Diagnóstico rápido antes de una demostración |
| `enlace_vivo.sh` | Ping a un radio cada pocos segundos con su calidad (bueno, regular, débil, perdido), la señal directa al centro según el registro de wsbrd y los últimos 10 resultados | **Acomodar los radios en campo** viendo el enlace en vivo |
| `tiempo_union.py` | Lee el registro de wsbrd y calcula, para cada radio, en qué segundo pasó por cada etapa de la unión: oído → EAPOL → DHCP → registro (ARO/DAO) → conectado | Medir el **tiempo de unión y de recuperación** (prueba ME-03) |
| `medir_alcance.py` | Cada 2 s registra ping y señal de un nodo en un CSV (`mediciones/`). Mientras caminas escribes la distancia y Enter, y queda marcada con la hora. Al final muestra un resumen por marca | Pruebas de **alcance** (señal y pérdida según la distancia, prueba ME-01) |

---

## 7. Punto de acceso — [`Punto_Acceso_RPi4/`](Punto_Acceso_RPi4/)

Código de la Raspberry Pi 4 del punto GT01: portal web del ciudadano (`RED-EMERGENCIA-GT01`), API `POST /api/reports`, cola SQLite y `mesh.py`, que le dicta los reportes al radio por UART3 y reintenta hasta recibir el `OK` del centro. Protocolo en el [Documento 3](../Documentos/03_Protocolo_Punto_Centro.md).

`raiz/` replica las rutas reales de la Pi (`raiz/opt/gt/app/main.py` va en `/opt/gt/app/main.py`). Pruebas unitarias en `tests/` (`python3 -m unittest discover -s tests`). Instalación, servicios y documentos de campo en su [README](Punto_Acceso_RPi4/README.md).

---

**No se versionan:** `reportes.db`, `/root/.cpcd/binding.key`, llaves privadas, contraseñas ni las carpetas `autogen/`, `cmake_gcc/` y `build/` de Simplicity Studio. Simplicity Studio las regenera al importar el `.slcp`.
