# Proyecto 3 — WiLink: red urbana resiliente Wi-SUN para reportes de emergencia

## De qué trata el proyecto

**WiLink** es una red que sigue funcionando cuando las demás fallan. Después de un sismo o un apagón, sin energía, sin celular y sin internet, un ciudadano llega a un **punto de encuentro** (un parque o un campus; en las pruebas, el punto GT01 «LaNubia»), se conecta al Wi-Fi `RED-EMERGENCIA-GT01` y llena un formulario para pedir ayuda: elige el organismo (Bomberos y Gestión del Riesgo, Salud o Policía) y la situación (por ejemplo, incendio, persona atrapada, inundación, persona inconsciente o robo en curso), y describe lo que pasa.

El punto de encuentro es una **Raspberry Pi 4 Model B** con un módulo de radio **Wi-SUN WS8858FLS** (chip **Silicon Labs EFR32FG25**, 902–928 MHz) conectado por **UART**. La Pi 4 le dicta el reporte a su radio. El reporte viaja **de poste en poste** por una malla Wi-SUN, con módulos WS8858FLS que hacen de repetidores, hasta el **centro de mando** (Bomberos Manizales, Estación Fundadores).

En el centro, el **Border Router** es un kit **Silicon Labs EFR32FG25 Pro Kit (FG25-PK6011A)**: mainboard BRD4002A + radio board **BRD4270B** con firmware **RCP**. El kit va conectado por USB a un **PC con Linux**, que corre `cpcd` (enlace serial cifrado con el radio) y `wsbrd` (la pila Wi-SUN, que expone la red como la interfaz IPv6 `tun0`). Allí `centro.py` valida el reporte, le asigna un radicado (`CR-0012`), lo guarda en SQLite, confirma la recepción al punto y lo muestra en el **panel web de Bomberos**.

La red tiene **doble propósito**: en el día a día, los nodos de los postes pueden reportar el estado del alumbrado público; en una emergencia, transportan los reportes de los ciudadanos.

El proyecto nació en el **Hackathon UNAL Manizales 2026** (equipo WILINK, vertical 03: Energía y conectividad). También sirve para evaluar Wi-SUN como capa de comunicación del proyecto de investigación *Prototipo de un Gateway IoT* (HERMES 64274).

> **Cambio de arquitectura (V2, 4-dic-2026).** La primera versión usaba una Raspberry Pi 5 con una HAT Wi-SUN como centro. Esa Pi 5 no era del equipo, así que el Border Router pasó a ser el kit FG25-PK6011A conectado a un PC con Linux. Detalle en el [Documento 1, sección 2.1](Documentos/01_Especificacion_tecnica_y_arquitectura.md#21-evolución-de-la-arquitectura).

## Diagrama de la red

```mermaid
flowchart LR
    C["📱 Ciudadano"] -- "Wi-Fi<br/>RED-EMERGENCIA-GT01" --> P4["Raspberry Pi 4<br/>portal + cola SQLite"]
    P4 -- "UART3 · 115200<br/>consola de texto" --> N1["WS8858FLS d0de<br/>SoC Socket (punto)"]
    N1 -. "Wi-SUN 915 MHz" .-> R["WS8858FLS d0df<br/>SoC Socket (repetidor)"]
    R -. "Wi-SUN 915 MHz" .-> K["Kit FG25-PK6011A<br/>BRD4002A + BRD4270B<br/>firmware RCP (2361)"]
    N1 -. "1 salto" .-> K
    K -- "USB (VCOM)<br/>921600 · RTS/CTS<br/>CPC cifrado" --> PC["PC Linux<br/>cpcd + wsbrd (tun0)<br/>centro.py"]
    PC --> B["💻 Panel de Bomberos<br/>:8080"]
```

*Punto de encuentro (izquierda) → repetidores en postes → centro de mando (derecha). Diagrama completo en el [Documento 1](Documentos/01_Especificacion_tecnica_y_arquitectura.md#12-diagrama-de-bloques-del-sistema).*

![Montaje del punto de acceso WiLink: Raspberry Pi 4 y radio WS8858FLS en su carcasa](Imagenes/Montaje_punto_2026-12-09.jpg)

*Montaje del punto de acceso: Raspberry Pi 4 y radio WS8858FLS en la carcasa del prototipo (9-dic-2026).*

![Centro de mando WiLink: kit FG25-PK6011A con la radio board BRD4270B y su antena](Imagenes/Montaje_centro.jpg)

*Centro de mando: kit FG25-PK6011A (mainboard BRD4002A + radio board BRD4270B con antena), con el firmware RCP del Border Router.*

> Pendiente: capturas del panel y del portal ([Imagenes/](Imagenes/)).

## Video del funcionamiento

[▶ Ver el funcionamiento de WiLink en YouTube](https://youtube.com/shorts/Jsyuw-kYXtU?si=V9LVOOR9g2K0ob7B)

*Demostración: celular → portal → malla Wi-SUN → centro de mando.*

## Integrantes

| # | Integrante | Rol técnico |
|---|---|---|
| 1 | Juan David Romero Calderón | Arquitectura de red y software del centro de mando |
| 2 | Sebastián Tovar Jiménez | Diseño de red, puesta en marcha y documentación de hardware |
| 3 | Juan Pablo Vargas Córdoba | Verificación, pruebas de campo y gestión del repositorio |

Actividades de cada uno en la [declaración de participación](Documentos/04_Declaracion_participacion.md).

## Características

- **Malla Wi-SUN FAN 1.1** (dominio NA, plan de canales 1, PHY 0x02: FSK a 50 kbps con salto de frecuencia), con autenticación **EAP-TLS / 802.1X**, cifrado AES-CCM en el aire, IPv6 (6LoWPAN) y enrutamiento **RPL**.
- **Comunicación SBC ↔ microcontrolador:**
  - Punto: Raspberry Pi 4 ↔ EFR32FG25 (SoC Socket) por **UART3**, con la consola de comandos.
  - Centro: PC Linux ↔ EFR32FG25 (RCP) por **USB/UART a 921600 con RTS/CTS** y el protocolo **CPC** cifrado con **ECDH**.
- **La red se ve desde Linux como una red IPv6 más** (`tun0`, prefijo `fd12:3456::/64`). Cualquier programa habla con los nodos por su IPv6.
- **Multisalto:** un nodo puede llegar al centro a través de otro, y la red se reorganiza sola si un repetidor se apaga. Verificado en V1 (21-nov); en V2 está pendiente (el punto sigue eligiendo el enlace directo con el centro).
- **Centro de recepción:** receptor UDP (puerto 1234) + SQLite con campos alineados a **CAP 1.2**, radicados `CR-NNNN`, prioridades, detección de duplicados y de turnos faltantes, y confirmación `OK|LANUBIA|turno|CR-NNNN` al punto.
- **Panel web de Bomberos:** emergencias *sin ver* ordenadas por prioridad, con el tiempo de espera de cada una (ámbar a los 2 min y rojo a los 5 min) y un botón **"Visto"** que las pasa a *ya vistas*; personas a salvo con buscador; radios en la red comprobados con ping; otros mensajes de radio; alerta sonora con los reportes nuevos. Se actualiza en vivo y funciona sin internet.

## Entregables

| Entregable exigido | Dónde está | Estado |
|---|---|---|
| **Descripción del sistema** | [Documento 1](Documentos/01_Especificacion_tecnica_y_arquitectura.md) (secciones 1, 2 y 6) · [Documento 3: protocolo](Documentos/03_Protocolo_Punto_Centro.md) | Borrador |
| **Análisis de requerimientos** | [Documento 1, sección 3](Documentos/01_Especificacion_tecnica_y_arquitectura.md#3-requerimientos-y-restricciones) | Borrador |
| **Matriz de verificación** (pruebas unitarias y de integración, incluidas las de bring-up y factory reset, con quién implementa y quién prueba) | [Documento 2](Documentos/02_Matriz_verificacion_y_plan_de_pruebas.md) · [guía de ejecución](Documentos/Guia_ejecucion_pruebas.md) · [evidencias](Documentos/Resultados_Pruebas/) | Borrador: 30 de 43 requisitos verificados y 1 que no cumple (privacidad de la API de la Pi). Responsables completos; faltan algunas evidencias |
| **Repositorio de GitHub con los códigos** | [Código fuente](Codigo/) · [instalación, bring-up y factory reset](INSTALACION.md) | Subidos: firmware, centro, punto de acceso (Pi 4), configuración, scripts y pruebas unitarias |
| **Reporte de roles, actividades y aportes** | [Documento 4](Documentos/04_Declaracion_participacion.md) | Completo |
| **Declaración de uso de IA** (momentos, mecanismos, propósitos, chats y verificación) | [Documento 5](Documentos/05_Declaracion_uso_IA.md) · [Documento 6: registro de conversaciones](Documentos/06_Registro_conversaciones.md) | Borrador |
| **Video explicativo** | [YouTube](https://youtube.com/shorts/Jsyuw-kYXtU?si=V9LVOOR9g2K0ob7B) | Subido |

### Elementos mínimos del enunciado

| Elemento | Cómo lo cubre WiLink | Estado |
|---|---|---|
| Comunicación SBC – microcontrolador | Raspberry Pi 4 ↔ EFR32FG25 (UART3 + consola), y PC ↔ EFR32FG25 del kit (USB/UART + CPC cifrado) | Implementado |
| Sensado o actuación de una variable física | *Por definir* | Pendiente |
| Bring-up (configuración inicial con manual de usuario) | [INSTALACION.md, sección 5](INSTALACION.md#5-bring-up-configuración-inicial) | Pendiente |
| Factory reset (retorno al bring-up) | [INSTALACION.md, sección 7](INSTALACION.md#7-factory-reset) | Pendiente |
| Interfaz gráfica / web | Panel de Bomberos y portal del punto de encuentro | Implementado |
| Caja o carcasa prototipo | *Por definir* | Pendiente |
| Instrumentación soft (memoria, CPU, periféricos, canal de red) | *Por definir* | Pendiente |

## Estructura

```
Proyecto_3_WiLink/
├── README.md                  Este archivo: descripción, diagrama e índice de entregables
├── INSTALACION.md             Montaje, flasheo, bring-up, uso, factory reset y solución de problemas
├── Codigo/
│   ├── Firmware_EFR32FG25/    Proyectos de Simplicity Studio (RCP del kit y nodo SoC Socket)
│   ├── Centro_PC/             Software del centro de recepción (receptor, base de datos, panel)
│   ├── Punto_Acceso_RPi4/     Portal y cola del punto de encuentro
│   ├── Configuracion/         cpcd.conf, wsbrd.conf y servicios systemd
│   └── Scripts/               wisun_nodos.py, revisar.sh, tiempo_union.py, medir_alcance.py
├── Documentos/
│   ├── 01 … 06 *.md           Documentos del proyecto (Markdown)
│   ├── Guia_ejecucion_pruebas.md
│   └── Resultados_Pruebas/    Evidencias (logs) de cada prueba
├── Imagenes/                  Diagramas, fotos del montaje y capturas
└── Video/                     Enlace al video del funcionamiento
```

## Estado de la verificación

**30 de 43 requisitos verificados** (8-dic-2026), 2 parciales, 2 en progreso, 8 por ejecutar y 1 que no cumple: la API de la Pi deja leer reportes sin iniciar sesión (defecto 37).

| Elemento | Estado |
|---|---|
| Border Router V2 (kit + PC): `cpcd` + `wsbrd` listos, `tun0` activa | Verificado (4-dic) |
| **Celular → portal → Pi 4 → malla → centro → radicado → confirmación** (punto GT01 «LaNubia») | **Verificado**: todos los reportes del punto confirmados, sin duplicados (radicados hasta CR-0022, 5-dic) |
| Reintentos sin duplicados con un enlace débil (−93 dBm) | Verificado (4-dic): 7 de 14 envíos reintentados, ningún duplicado |
| Código T7 «Seguridad / Policía» de extremo a extremo | Verificado (5-dic): NUBIA-000021 → CR-0022 |
| Punto de acceso: arranque solo, firewall, límite de reportes y de inicio de sesión | Verificado en campo (5-dic) |
| Pruebas unitarias automáticas | Centro: 53 OK + 1 fallo esperado (defecto 32). Punto: 59 OK |
| Multisalto por el repetidor d0df | Parcial: el punto siguió eligiendo el enlace directo con el centro (4-dic). Verificado en V1 (21-nov) |
| Recuperación sola de la red | Parcial: tras reiniciar la Pi, su radio no volvió hasta reiniciar el Border Router (defecto 33) |
| Unión de nodos, UDP centro → nodo, panel (visto, radios en línea) | Verificado en V1 (20 y 21-nov). **Por repetir en V2** |
| Arranque autónomo del centro | `cpcd` y `wsbrd` con servicio `systemd`; `centro.py` todavía a mano |
| Bring-up, factory reset, sensado, instrumentación soft, carcasa | Pendiente |
| Alcance, potencia de transmisión, consumo | No medido (`medir_alcance.py` listo) |

Detalle completo en la [matriz de verificación](Documentos/02_Matriz_verificacion_y_plan_de_pruebas.md#2-matriz-de-verificación).

## Plataforma

| Componente | Detalle |
|---|---|
| Border Router (radio) | **EFR32FG25 Pro Kit FG25-PK6011A**: mainboard BRD4002A + radio board **BRD4270B** (EFR32FG25B222F1920IM56, 902–928 MHz, +16 dBm), firmware *Wi-SUN RCP* |
| Host del Border Router | **PC con Linux**: **cpcd 4.9.1**, **wsbrd 2.10.3**, Python 3 |
| Punto de acceso | **Raspberry Pi 4 Model B** (2 GB, Debian aarch64) + módulo **WS8858FLS** (EFR32FG25A221F1920IM56) con firmware *Wi-SUN SoC Socket* |
| Repetidores | Módulos **WS8858FLS** con batería, firmware *Wi-SUN SoC Socket* |
| Herramientas | Simplicity Studio 6 + Simplicity SDK 2026.6.2, Simplicity Commander (el mismo kit sirve de programador) |
| Curso | Universidad Nacional de Colombia, sede Manizales — Programación de sistemas Linux embebido |
