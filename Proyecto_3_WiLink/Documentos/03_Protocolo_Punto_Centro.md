# Documento 3 — Protocolo entre el Punto de Encuentro y el centro

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026

## 1. Alcance

Este documento define cómo se comunican la Raspberry Pi 4 del punto de encuentro y su radio, y el formato de los reportes que viajan por UDP hasta el centro de recepción y de las respuestas del centro.

## 2. Capa física y de enlace

| Tramo | Medio | Parámetros |
|---|---|---|
| Pi 4 ↔ radio del punto | UART3 (`/dev/ttyAMA3`) | 115200 baudios, 8N1, sin control de flujo, comandos de texto terminados en `\r\n` |
| Radio ↔ radio | Wi-SUN FAN 1.1 | 902–928 MHz, FSK a 50 kbps, salto de frecuencia, AES, 6LoWPAN / IPv6 / RPL |
| Radio del centro (kit) ↔ PC | USB → VCOM del J-Link (`/dev/serial/by-id/…`) | UART a 921600 baudios con RTS/CTS, protocolo CPC cifrado (ECDH) |
| Transporte | UDP sobre IPv6 | Destino `fd12:3456::b635:22ff:fe98:2361` (centro, ID …2361), puerto **1234** |

## 3. Comandos de la consola del SoC Socket

| Comando | Qué hace |
|---|---|
| `wisun get wisun` | Estado. Debe decir `join_state = Operational (5)` |
| `wisun udp_client` | Abre un socket UDP y muestra su número (ej.: `11`) |
| `wisun socket_write <id> <ipv6> <puerto> <texto>` | Envía un datagrama (sin espacios: se usa `_`) |
| `wisun socket_read <id>` | Lee la respuesta (ej.: `OK\|ENEA\|20\|CR-0012`) |
| `wisun ping <ipv6>` | Ping desde el radio |
| `wisun disconnect`, `wisun join_fan11`, `wisun reset`, `wisun save` | Control de la conexión |

**Límite:** la consola acepta **127 caracteres por comando**. `wisun socket_write <id> <ipv6> 1234 ` ocupa unos 58, así que **quedan unos 68 caracteres para el mensaje**. Lo que sobra se corta.

## 4. Formatos de reporte

| Formato | Estructura | Ejemplo |
|---|---|---|
| **Completo** | `PUNTO\|turno\|Tn\|Cn\|Sn\|nombre\|referencia\|detalle` | `ENEA\|20\|T1\|C2\|S1\|Carlos_Gomez\|Frente_a_la_iglesia\|Persona_herida` |
| **Corto** | `tipo;punto;turno;sector;detalle` | `S;LaNubia;20;ENA;Prueba_Unica` |
| Texto libre | Cualquier otro | `Hola_centro` → se guarda en "mensajes libres" sin respuesta |

El centro convierte `_` en espacio.

### 4.1 Códigos del formulario

| Situación | Tipo en el centro | Cantidad | Sector (La Enea) |
|---|---|---|---|
| T1 Personas heridas / atención médica | S (Salud) | C1: 1 persona | S1 Aquí mismo, en el Parque de La Enea |
| T2 Personas atrapadas / rescate | R (Rescate) | C2: 2 a 5 | S2 Alrededores del parque / zona comercial |
| T3 Incendio / fuga de gas | F (Incendio) | C3: 6 a 15 | S3 Sector residencial / vereda La Enea |
| T4 Daño estructural / vía cerrada | I (Infraestructura) | C4: más de 15 | S4 Vía principal / acceso Lusitania o Aeropuerto |
| T5 Persona extraviada / búsqueda | R (Rescate) | | S5 Otro sector cercano |
| T6 Agua / albergue / ayuda | O (Otro) | | |

### 4.2 Prioridad

| Prioridad | Tipos |
|---|---|
| 1 | Rescate, salud e incendio |
| 2 | Infraestructura |
| 3 | Otro |
| 4 | A salvo |

C3 y C4 (6 o más personas) suben un nivel.

## 5. Respuestas del centro

Se envían a la misma IP y al mismo puerto de origen del reporte.

| Caso | Respuesta |
|---|---|
| Reporte nuevo | `OK\|ENEA\|20\|CR-0012` |
| Reenvío (duplicado) | `OK\|ENEA\|20\|CR-0012` (mismo radicado) |
| Error | `ERR\|ENEA\|20\|motivo` |
| Formato corto | `OK;LaNubia;20;CR-0012` |

## 6. Confiabilidad

- **Duplicado** = mismo punto + turno + contenido: se responde con el radicado original.
- **Turno repetido con otro contenido** (por ejemplo, si el punto se reinició): se guarda como reporte nuevo con el aviso "turno repetido".
- **Turnos faltantes:** si llega el 7 y luego el 9, el centro avisa "falta el 8".
- **Lado del punto** (responsabilidad del equipo del punto): reenviar hasta recibir `OK`, con espera creciente; usar el mismo nombre de punto en los dos formatos; volver a abrir el socket si el radio se reinicia.
