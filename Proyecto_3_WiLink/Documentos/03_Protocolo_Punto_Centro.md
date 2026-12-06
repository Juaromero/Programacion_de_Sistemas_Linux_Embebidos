# Documento 3 — Protocolo entre el Punto de Encuentro y el centro

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026

## 1. Alcance

Este documento define cómo la Raspberry Pi 4 del punto de encuentro (punto **GT01 «LaNubia»**) le dicta los reportes a su radio, el formato de los reportes que viajan por UDP hasta el centro de mando, las respuestas del centro y la política de reintentos. Corresponde a la versión del 5-dic-2026, que agrega el código **T7 (Seguridad / Policía)** y el nombre de la situación al inicio del detalle. Se verificó de extremo a extremo el 4-dic con 7 reportes ([Documento 2, sección 4.2](02_Matriz_verificacion_y_plan_de_pruebas.md#42-punto--centro-4-de-diciembre)) y el 5-dic con T7 ([sección 4.3](02_Matriz_verificacion_y_plan_de_pruebas.md#43-punto-de-acceso-en-campo-5-de-diciembre)).

## 2. Capa física y de enlace

| Tramo | Medio | Parámetros |
|---|---|---|
| Celular ↔ Pi 4 | Wi-Fi `RED-EMERGENCIA-GT01` (abierta, red 192.168.50.0/24) | Portal web; `POST /api/reports` |
| Pi 4 ↔ radio del punto (d0de) | UART3 (`/dev/ttyAMA3`) | 115200 baudios, 8N1, sin control de flujo, comandos de texto terminados en `\r\n` |
| Radio ↔ radio | Wi-SUN FAN 1.1 | 902–928 MHz, FSK a 50 kbps, salto de frecuencia, AES, 6LoWPAN / IPv6 / RPL |
| Radio del centro (kit) ↔ PC | USB → VCOM del J-Link (`/dev/serial/by-id/…`) | UART a 921600 baudios con RTS/CTS, protocolo CPC cifrado (ECDH) |
| Transporte | UDP sobre IPv6 | Destino `fd12:3456::b635:22ff:fe98:2361` (centro, ID …2361), puerto **1234** |

## 3. Comandos de la consola del radio (firmware `nodo_socket`)

| Comando | Qué hace |
|---|---|
| `wisun get wisun` | Estado. Debe decir `join_state = Operational (5)` |
| `wisun udp_client` | Abre un socket UDP; el radio responde `[Socket created: N]` |
| `wisun socket_write <id> <ipv6> <puerto> <texto>` | Envía un datagrama (sin espacios: se usa `_`) |
| `wisun socket_read <id>` | Lee la respuesta (ej.: `OK\|LANUBIA\|7\|CR-0007`) |
| `wisun ping <ipv6>` | Ping desde el radio |
| `wisun disconnect` / `wisun join_fan11` | Sale de la red y vuelve a unirse (así se "reinicia" el enlace) |
| `wisun mac_deny <mac>` | Ignora a un vecino (solo para pruebas; **sin** `wisun save`) |

> ⚠️ **`wisun reset` borra la configuración del radio.** No usarlo para reiniciar el enlace.

**Límite:** el firmware `nodo_socket.s37` (grabado en d0de, d0df y d117) acepta **255 caracteres por comando** (`SL_CLI_INPUT_BUFFER_SIZE = 256`). `wisun socket_write <id> <ipv6> 1234 ` ocupa unos 60, así que el punto limita el mensaje a **180 bytes** y cabe con margen. Con el firmware anterior (128 caracteres) solo cabían unos 68; por eso se recompiló. Lo que pase con un reporte muy largo se comprueba en RB-03.

## 4. Formato de los reportes

### 4.1 Formato completo (el que usa el punto)

```
PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle
```

Ejemplo con el formato de NUBIA-000021 (Policía / «Robo en curso», confirmado como CR-0022; sector y nombre ilustrativos):

```
LANUBIA|21|T7|C0|Bloque_H|Juan||Robo_en_curso:_Prueba_T7
```

| Campo | Contenido | Reglas del punto |
|---|---|---|
| `PUNTO` | Nombre del punto | `LANUBIA`. Debe ser el mismo en todos los formatos |
| `turno` | Número consecutivo del reporte en el punto | El texto completo se guarda (`payload`) y se reenvía idéntico |
| `Tn` | Situación (tabla 4.3) | Sale del organismo y la situación elegidos en el portal (tabla 4.4). Sin organismo, del tipo: S→T1, R→T2, F→T3, I→T4, P→T7; O, B o desconocido → T6 |
| `Cn` | Cantidad de personas | Hoy siempre `C0` (sin especificar) |
| `sector` | Texto libre | Máximo 60 caracteres; si falta, `Sin_sector` |
| `nombre` | Texto libre | Máximo 35 caracteres; si falta, `Sin_nombre` |
| `referencia` | Texto libre | Puede ir vacío |
| `detalle` | Nombre de la situación + descripción | Empieza con el nombre de la situación elegida y `:_` (`Robo_en_curso:_…`). Si el mensaje no cabe en 180 bytes se recorta la descripción, nunca el nombre de la situación |

Reglas de texto: solo ASCII, sin `|`, `;`, `"` ni caracteres de control, y espacios convertidos en `_`. Tope total de 180 bytes. El centro convierte `_` en espacio.

### 4.2 Otros formatos que acepta el centro

| Formato | Estructura | Ejemplo |
|---|---|---|
| Corto | `tipo;punto;turno;ubicacion;nombre` | `S;LaNubia;20;ENA;Prueba_Unica` |
| Texto libre | Cualquier otro | `Hola_centro` → se guarda en "mensajes libres" sin respuesta |

### 4.3 Códigos

| Situación | Tipo en el centro | Cantidad |
|---|---|---|
| T1 Personas heridas / atención médica | S (Salud) | C0: sin especificar |
| T2 Personas atrapadas / rescate | R (Rescate) | C1: 1 persona |
| T3 Incendio / fuga de gas | F (Incendio) | C2: 2 a 5 |
| T4 Daño estructural / vía cerrada | I (Infraestructura) | C3: 6 a 15 |
| T5 Persona extraviada / búsqueda | R (Rescate) | C4: más de 15 |
| T6 Agua / albergue / ayuda | O (Otro) | |
| T7 Seguridad / Policía | P (Seguridad) | |

> El punto ya **no** usa T5: el portal no tiene ese tipo y en el centro la letra `B` significa "a salvo", así que se quitó la conversión B→T5.

### 4.4 Organismo y situación → código

El portal pide primero el **organismo** y luego la **situación**. La tabla vive en `situaciones.py` de la Pi y la usan el portal y `mesh.py`.

| Organismo | Situaciones | Código |
|---|---|---|
| Bomberos y Gestión del Riesgo | Incendio en vivienda, forestal o de vehículo; fuga de gas; materiales peligrosos | T3 |
| | Persona atrapada en altura o en un vehículo; estructura colapsada; rescate en agua; inundación | T2 |
| | Árbol caído; cable o poste con riesgo eléctrico | T4 |
| Salud (CRUE) | Las 9 situaciones (persona inconsciente, dificultad para respirar, dolor en el pecho, herida por arma, caída, intoxicación, parto, accidente de tránsito con heridos, convulsión) | T1 |
| Policía Nacional | Las 5 situaciones (robo en curso, agresión o riña, alteración del orden público, amenaza o persona sospechosa, violencia intrafamiliar) | T7 |

Si se elige el organismo sin situación, se usa su código por defecto: Bomberos T3, Salud T1, Policía T7.

> Todos los reportes van al mismo centro de mando, sea cual sea el organismo elegido (defecto 35 del Documento 2).

### 4.5 Prioridad en el centro

| Prioridad | Tipos |
|---|---|
| 1 | Rescate, salud e incendio |
| 2 | Infraestructura y seguridad (T7) |
| 3 | Otro |
| 4 | A salvo |

C3 y C4 (6 o más personas) suben un nivel.

## 5. Respuestas del centro

Se envían a la misma IP y al mismo puerto de origen del reporte.

| Caso | Respuesta | Qué hace el punto |
|---|---|---|
| Reporte nuevo | `OK\|LANUBIA\|7\|CR-0007` | Pasa el reporte a `synced` y guarda el radicado |
| Reenvío (duplicado) | `OK\|LANUBIA\|5\|CR-0004` (mismo radicado) | Igual |
| Error | `ERR\|LANUBIA\|7\|motivo` | Lo pasa a `rechazado` y no lo reintenta |
| Formato corto | `OK;LaNubia;20;CR-0012` | — |

El punto reconoce las respuestas **solo al inicio de una línea**, para no confundirlas con el eco de su propio envío.

## 6. Confiabilidad

### 6.1 En el centro

- **Duplicado** = mismo punto + turno + contenido: se responde con el radicado original. Comprobado con NUBIA-000005, que llegó 2 veces y recibió el mismo CR-0004.
- **Turno repetido con otro contenido** (por ejemplo, si el punto se reinició): se guarda como reporte nuevo con el aviso "turno repetido".
- **Turnos faltantes:** si llega el 7 y luego el 9, el centro avisa "falta el 8".

### 6.2 En el punto (`mesh.py`)

- **Un reporte en vuelo a la vez**, con **40 s** de espera por la respuesta (`GT_MESH_ACK_WAIT=40`). Antes eran 20 s, pero hubo respuestas que tardaron más por radio.
- **Sin respuesta:** reintentos a 1, 2, 4, 8 y 10 minutos, para siempre. Se alternan los reportes nuevos con los reintentos.
- **Reenvío idéntico:** el texto se reenvía igual (`payload`), así que el centro no duplica.
- **Sockets:** cada socket propio se anota en `mesh-sockets.json`; al arrancar se cierran los que quedaron abiertos. El servidor UDP del radio nunca se cierra. Si el radio dice `invalid socket`, se abre otro.
- **Mientras tanto:** el reporte queda guardado en la Pi y el portal muestra "Enviado… esperando confirmación".

### 6.3 Comportamiento observado con un enlace débil

Con el enlace directo punto → centro en **−93 dBm**, 7 de los 14 envíos del 4-dic necesitaron reintento, y una respuesta tardó más de 20 s. La política de reintentos recuperó todos los reportes. En el peor caso (NUBIA-000006), el reporte llegó al 4.º intento.
