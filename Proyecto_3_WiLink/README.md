# Proyecto 3 — WiLink: red urbana resiliente Wi-SUN para reportes de emergencia

## De qué trata el proyecto

**WiLink** es una red que sigue funcionando cuando las demás fallan. Después de un sismo o un apagón, cuando no hay energía, celular ni internet, un ciudadano llega a un **punto de encuentro** (un parque, por ejemplo La Enea), se conecta al Wi-Fi `EMERGENCIA-LA-ENEA` y llena un formulario para pedir ayuda (personas heridas, atrapadas, incendio, daño estructural, persona extraviada, agua o albergue) o para avisar que está a salvo.

El reporte pasa de la **Raspberry Pi 4** del punto a su radio **Wi-SUN** (módulo Silent Smart con chip **Silicon Labs EFR32FG25**, 902–928 MHz) por **UART**. Luego viaja **de poste en poste** por una malla Wi-SUN hasta el **centro de recepción** (Bomberos Manizales, Estación Fundadores). El centro es una **Raspberry Pi 5** con una **HAT Wi-SUN** que funciona como *Border Router* (`wsbrd` + `cpcd`). Allí el reporte se valida, recibe un número de radicado (`CR-0012`) y se guarda en SQLite. El centro confirma la recepción al punto y muestra el reporte en un **panel web de Bomberos**, al que se entra por el Wi-Fi propio de la Pi 5 (`BOMBEROS-CENTRO`, `http://10.42.0.1:8080`).

La red tiene **doble propósito**. En el día a día, los nodos de los postes pueden reportar el estado del alumbrado público. En una emergencia, transportan los reportes de los ciudadanos.

El proyecto nació en el **Hackathon UNAL Manizales 2026** (equipo WILINK, vertical 03: Energía y conectividad). También sirve para evaluar Wi-SUN como capa de comunicación del proyecto de investigación *Prototipo de un Gateway IoT* (HERMES 64274).

## Diagrama de la red

```mermaid
flowchart LR
    C["📱 Ciudadano"] -- "Wi-Fi<br/>EMERGENCIA-LA-ENEA" --> P4["Raspberry Pi 4<br/>portal 192.168.4.1<br/>cola SQLite"]
    P4 -- "UART3 115200<br/>consola de texto" --> N1["Silent Smart d0df<br/>SoC Socket"]
    N1 -. "Wi-SUN 915 MHz" .-> R["Repetidor d0e1<br/>SoC Socket (poste)"]
    R -. "Wi-SUN 915 MHz" .-> H["HAT Wi-SUN ca11<br/>firmware RCP"]
    H -- "UART4 115200<br/>CPC cifrado" --> P5["Raspberry Pi 5<br/>cpcd + wsbrd + centro.py"]
    P5 -- "Wi-Fi BOMBEROS-CENTRO" --> B["💻 Panel de Bomberos<br/>http://10.42.0.1:8080"]
```

*Punto de encuentro (izquierda) → repetidores en postes → centro de recepción (derecha). Diagrama completo en el [Documento 1](Documentos/01_Especificacion_tecnica_y_arquitectura.md#12-diagrama-de-bloques-del-sistema).*

> Pendiente: fotografía del montaje y capturas del panel y del portal ([Imagenes/](Imagenes/)).

## Video del funcionamiento

> Pendiente: enlace al video ([Video/](Video/)).

## Integrantes

| # | Integrante | C.C. | Rol técnico |
|---|---|---|---|
| 1 | Juan David Romero Calderón | 1122510542 | *Por definir* |
| 2 | Sebastián Tovar Jiménez | 1104939220 | *Por definir* |
| 3 | Juan Pablo Vargas Córdoba | 1076904755 | *Por definir* |

Actividades de cada uno en la [declaración de participación](Documentos/04_Declaracion_participacion.md).

## Características

- **Malla Wi-SUN FAN 1.1** (dominio NA, plan de canales 1, PHY 0x02: FSK a 50 kbps, 129 canales con salto de frecuencia) con autenticación **EAPOL / 802.1X**, cifrado AES en el aire, IPv6 (6LoWPAN) y enrutamiento **RPL**.
- **Comunicación SBC ↔ microcontrolador** en los dos extremos:
  - Centro: Pi 5 ↔ EFR32FG25 (RCP) por **UART4** con el protocolo **CPC** cifrado con **ECDH**.
  - Punto: Pi 4 ↔ EFR32FG25 (SoC Socket) por **UART3** con la consola de comandos.
- **Multisalto verificado:** el repetidor llega al centro a través del punto (2 saltos) y se recupera solo a 1 salto cuando el punto se apaga.
- **Centro de recepción:** receptor UDP (puerto 1234) + SQLite con campos alineados a **CAP 1.2**, radicados `CR-NNNN`, prioridades, detección de duplicados y de turnos faltantes, y confirmación `OK|ENEA|turno|CR-NNNN` al punto.
- **Panel web de Bomberos:** contadores, pestañas (emergencias, personas a salvo, estado de la red, historial, mensajes libres), estados de atención (nuevo → verificado → en camino → en sitio → atendido), alertas sonoras y visuales, y una lista de radios en línea comprobada con ping.
- **Wi-Fi propio** del centro (`BOMBEROS-CENTRO`, modo AP con NetworkManager), para usar el panel sin internet.

## Entregables

| Entregable exigido | Dónde está | Estado |
|---|---|---|
| **Descripción del sistema** | [Documento 1](Documentos/01_Especificacion_tecnica_y_arquitectura.md) (secciones 1, 2 y 6) · [Documento 3: protocolo](Documentos/03_Protocolo_Punto_Centro.md) | Borrador |
| **Análisis de requerimientos** | [Documento 1, sección 3](Documentos/01_Especificacion_tecnica_y_arquitectura.md#3-requerimientos-y-restricciones) | Borrador |
| **Matriz de verificación** (pruebas unitarias y de integración, incluidas las de bring-up y factory reset, con quién implementa y quién prueba) | [Documento 2](Documentos/02_Matriz_verificacion_y_plan_de_pruebas.md) · [evidencias](Documentos/Resultados_Pruebas/) | Borrador |
| **Repositorio de GitHub con los códigos** | [Código fuente](Codigo/) · [instalación, bring-up y factory reset](INSTALACION.md) | Pendiente subir los códigos |
| **Reporte de roles, actividades y aportes** | [Documento 4](Documentos/04_Declaracion_participacion.md) | Pendiente |
| **Declaración de uso de IA** (momentos, mecanismos, propósitos, chats y verificación) | [Documento 5](Documentos/05_Declaracion_uso_IA.md) · [Documento 6: registro de conversaciones](Documentos/06_Registro_conversaciones.md) | Borrador |
| **Video explicativo** | [Video/](Video/) | Pendiente |

### Elementos mínimos del enunciado

| Elemento | Cómo lo cubre WiLink | Estado |
|---|---|---|
| Comunicación SBC – microcontrolador | Pi 5 ↔ EFR32FG25 (UART4 + CPC cifrado) y Pi 4 ↔ EFR32FG25 (UART3 + consola) | Implementado y verificado |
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
│   ├── Firmware_EFR32FG25/    Proyectos de Simplicity Studio (RCP de la HAT y nodo SoC Socket)
│   ├── Centro_RPi5/           Software del centro de recepción (receptor, base de datos, panel)
│   ├── Punto_Acceso_RPi4/     Portal y cola del punto de encuentro
│   ├── Configuracion/         cpcd, wsbrd, config.txt y Wi-Fi del centro
│   └── Scripts/               Utilidades (wisun_nodos.py)
├── Documentos/
│   ├── 01 … 06 *.md           Documentos del proyecto (Markdown)
│   └── Resultados_Pruebas/    Evidencias (logs) de cada prueba
├── Imagenes/                  Diagramas, fotos del montaje y capturas
└── Video/                     Enlace al video del funcionamiento
```

## Estado de la verificación

| Elemento | Estado |
|---|---|
| Border Router en la Pi 5 con la HAT (`cpcd` + `wsbrd`) | Verificado (20-nov-2026) |
| Autenticación y unión de nodos (EAPOL → DHCPv6 → RPL DAO) | Verificado |
| Ping del centro a los nodos (1 salto: 136–240 ms; 2 saltos: ~477 ms) | Verificado |
| UDP centro ↔ nodo y reportes reales con radicado | Verificado |
| Malla multisalto y recuperación automática | Verificado (21-nov-2026) |
| Portal del punto → centro → confirmación `OK` | Verificado |
| Panel por el Wi-Fi propio de la Pi 5 | Verificado |
| Servicios `systemd` (arranque autónomo) | Pendiente |
| Bring-up, factory reset, sensado, instrumentación soft, carcasa | Pendiente |
| Alcance, potencia de transmisión, consumo | No medido |

Detalle completo en la [matriz de verificación](Documentos/02_Matriz_verificacion_y_plan_de_pruebas.md#2-matriz-de-verificación).

## Plataforma

| Componente | Detalle |
|---|---|
| Radios | Módulos **Silent Smart** WS8858FLS / WS8855FLS y HAT *Wi SUN-EVB-V1.0*, chip **Silicon Labs EFR32FG25A221F1920IM56** (sub-GHz, hasta +16 dBm) |
| Firmware de los radios | **Simplicity Studio 6** + Simplicity SDK 2026.6.2: *Wi-SUN RCP* (centro) y *Wi-SUN SoC Socket* (punto y repetidores) |
| Centro (SBC) | **Raspberry Pi 5** 8 GB, Debian 13 (trixie) aarch64, **wsbrd 2.10.3**, **cpcd 4.9.1**, Python 3.13 |
| Punto de acceso (SBC) | **Raspberry Pi 4** 2 GB, Debian aarch64 |
| Programador | Silicon Labs Wireless Pro Kit BRD4002A (J-Link) + Simplicity Commander |
| Curso | Universidad Nacional de Colombia, sede Manizales — Programación de sistemas Linux embebido |
