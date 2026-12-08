# GT01 "LaNubia" → Centro WILINK v2: qué hay que cambiar en la Pi

**Para:** la sesión de Claude que trabaja en la Raspberry Pi 4 **WiLink** (punto de acceso GT01).
**De:** el equipo del centro de recepción (PC + kit Silicon Labs), 2026-12-04.
**Diagnóstico original de la Pi:** `arquitectura-accespoint.diagnostico-original.md` (arquitectura, servicios, rutas).

> **Cómo trabajar:** haz las tareas de la sección 4 **en orden y una a la vez**. Antes de cada cambio,
> muestra qué vas a tocar y **espera la confirmación del usuario**. Haz copia de respaldo de cada
> archivo antes de editarlo (`archivo.bak-AAAAMMDD`).

---

## 1. Qué pasa hoy (por qué no se confirma nada)

| # | Causa | Dónde se arregla |
|---|---|---|
| 1 | ~~Firewall del centro~~ — revisado: `ufw` está **inactivo** en el PC del centro, no bloquea nada. (Igual quedó guardada la regla `allow in on tun0 port 1234/udp` por si algún día se activa.) | — |
| 2 | La Pi envía **JSON** (`{"v":1,"id":"NUBIA-…"}`) y el centro **no entiende JSON**: lo guarda como "mensaje libre" y **no responde**. | **Pi** (tarea 2) |
| 3 | La Pi espera una confirmación con `"ok":true` + id; el centro responde `OK\|PUNTO\|turno\|CR-0001`. Nunca coinciden. | **Pi** (tarea 3) |
| 4 | Con ≥ 12 intentos el reporte se marca `failed` y **no se vuelve a transmitir nunca** (`mesh.py` `run_once`). NUBIA-000001…000006 están muertos. | **Pi** (tareas 5 y 6) |
| 5 | `SOCKET_RE` no reconoce `[Socket created: N]` → barrido de 160 sockets que además cierra el servidor UDP del radio. | **Pi** (tarea 4) |
| 6 | Reenvío cada ~49 s sin espera creciente: satura la malla (enlace del punto: señal −95 dBm, ping 1,6–4,5 s). | **Pi** (tarea 5) |

---

## 2. Contrato con el centro (definitivo, NO cambiar el lado del centro)

### 2.1 Destino

| Qué | Valor |
|---|---|
| Centro (Border Router) | **`fd12:3456::b635:22ff:fe98:2361`** |
| Puerto | **UDP 1234** |
| Dirección vieja (Pi 5, ya no existe) | `fd12:3456::da7a:3bff:fe3d:ca11` → eliminarla de todos lados |

### 2.2 Formato del reporte (texto, una línea, separado por `|`)

```
PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle
LANUBIA|6|T1|C0|Bloque_H|Sin_nombre|Frente_a_la_tienda|Persona_herida_en_la_pierna
```

| Campo | Qué poner | Reglas |
|---|---|---|
| `PUNTO` | `LANUBIA` (de `GT_POINT_NAME`, en MAYÚSCULAS) | solo letras, números, `_` o `-`; máx. 20. El centro lo pasa a mayúsculas. |
| `turno` | número del id: `NUBIA-000006` → `6` | entero ≥ 0, **único por reporte** y **siempre el mismo en cada reintento** |
| `Tn` | situación, según el `tipo` del reporte (tabla 2.3) | obligatorio |
| `Cn` | cuántas personas: `C1` 1 · `C2` 2–5 · `C3` 6–15 · `C4` >15 · **`C0` sin dato** | si el formulario no lo pregunta, **`C0`**. C3/C4 suben la prioridad. |
| `sector` | sector/ubicación escrito en el portal, texto libre | obligatorio; si viene vacío, `Sin_sector` |
| `nombre` | quién reporta, si el formulario lo pide | obligatorio; si no hay, `Sin_nombre` |
| `referencia` | punto de referencia, si existe | puede ir vacío (`…\|nombre\|\|detalle`) |
| `detalle` | la descripción del reporte | puede ir cortado (el centro lo acepta incompleto) |

**Limpieza de texto (todos los campos):**
- Espacios → `_` (el centro convierte `_` de vuelta en espacio). Saltos de línea → `_`.
- Quitar tildes y ñ → ASCII (`á→a`, `ñ→n`). Quitar `|`, `;`, `"` y caracteres de control.
- **Largo del mensaje ≤ 180 bytes.** La consola del radio admite 256 caracteres por línea y el
  comando `wisun socket_write N fd12:3456::b635:22ff:fe98:2361 1234 ` ya ocupa ~60. Si no cabe,
  recortar primero `detalle`, luego `referencia` (el centro además corta: nombre 35, referencia 40, detalle 80).
- Sin espacios en el mensaje no hacen falta comillas en `socket_write`.

### 2.3 Tipo del portal → situación del centro

| `tipo` en la Pi | `Tn` | Lo que ve el centro | Prioridad base |
|---|---|---|---|
| `S` salud | `T1` | Personas heridas / atención médica | 1 (crítica) |
| `R` rescate | `T2` | Personas atrapadas / rescate | 1 |
| `F` incendio (si se agrega al portal) | `T3` | Incendio / fuga de gas | 1 |
| `I` infraestructura | `T4` | Daño estructural / vía cerrada | 2 |
| `O` otro | `T6` | Solicitud de agua / albergue / ayuda | 3 |
| (búsqueda de persona, si se agrega) | `T5` | Persona extraviada / búsqueda | 1 |
| situaciones de **Policía** (robo, riña, amenaza…) — *agregado 2026-12-05* | `T7` | Seguridad / Policía | 2 (1 con `C3`/`C4`) |
| cualquier otro valor | `T6` | | |

La prioridad del portal (`baja…crítica`) **no se envía**: el centro la calcula con `Tn` y `Cn`.

### 2.4 Respuesta del centro

El centro responde **al mismo IP y puerto de origen** del datagrama, o sea al **socket cliente** que hizo
el `socket_write`. Se lee con `wisun socket_read N` de ese mismo socket.

| Respuesta | Significado | Qué hace la Pi |
|---|---|---|
| `OK\|LANUBIA\|6\|CR-0010` | Guardado en el centro con el radicado `CR-0010` | `sync_state='synced'`, `remote_id='CR-0010'`, `confirmed_at=now`. **Fin.** |
| `ERR\|LANUBIA\|6\|motivo…` | El centro lo recibió pero el formato está mal (el motivo dice qué) | Estado `rejected` (nuevo), guardar el motivo, **no reintentar** y mostrarlo en el panel de la Pi. |
| (nada) | No llegó, o se perdió la respuesta | Reintentar con espera creciente (tarea 5). |

- Expresiones para detectarla (el `PUNTO` sale en MAYÚSCULAS):
  `OK\|LANUBIA\|(\d+)\|((?:CR|AS)-\d+)` y `ERR\|LANUBIA\|(\d+)\|(.*)`. El grupo 1 es el turno → reporte.
- El motivo del `ERR` puede traer UTF-8 (tildes): decodificar con `errors="replace"`.
- **Reenviar es seguro:** si llega otra vez el mismo turno **con el mismo contenido**, el centro no
  duplica y vuelve a contestar el mismo `OK|…|CR-0010`. Por eso el mensaje de un reporte debe ser
  **idéntico byte a byte en todos los reintentos**: guárdalo en la base la primera vez
  (columna `payload`) y reenvía ese mismo texto. Si cambia el contenido con el mismo turno, el centro lo
  guarda como reporte nuevo con un aviso.
- Los mensajes que no tienen `|` ni `;` el centro los guarda como "mensaje libre" y **no responde**.
- **Pruebas:** usar el punto `PRUEBA` (o `PRUEBA_…`) en vez de `LANUBIA`, p. ej.
  `PRUEBA|1|T6|C0|Prueba|Claude_Pi||Prueba_manual`. El centro responde `OK|PRUEBA|1|CR-xxxx` igual,
  pero lo muestra aparte: no suena, no cuenta como emergencia y no altera los turnos de `LANUBIA`.

---

## 3. Reglas para esta sesión

- **NO** tocar Wi-Fi/hostapd/dnsmasq/nginx/firewall de la Pi ni `gt-ap-boot`: el punto de acceso tiene gente conectada.
- **NO** reflashear ni reconfigurar el radio.
- No cambiar el contrato de la sección 2. Si algo no calza (por ejemplo, el formato real de `socket_read`), **parar y preguntar**.
- Para usar la consola del radio a mano hay que detener `gt-mesh` (abre `/dev/ttyAMA3` en exclusivo) y volver a arrancarlo al final.
- Activar trazas mientras se prueba: `GT_MESH_DEBUG=1` en `/etc/gt/gt.env` + `sudo systemctl restart gt-mesh`.

---

## 4. Tareas, en orden

### Tarea 1 — Prueba manual de ida y vuelta (antes de tocar código)
Requisito: que el centro esté corriendo (`centro.py` escuchando en UDP 1234); el usuario lo confirma.
```bash
sudo systemctl stop gt-mesh
sudo picocom -b 115200 /dev/ttyAMA3
```
En la consola del radio:
```
wisun get wisun                      # debe decir Operational (5)
wisun ping fd12:3456::b635:22ff:fe98:2361
wisun udp_client                     # anotar N de [Socket created: N]
wisun socket_write N fd12:3456::b635:22ff:fe98:2361 1234 LANUBIA|900|T6|C0|Prueba|Claude_Pi||Prueba_manual
wisun socket_read N                  # esperar 5–10 s y repetir si sale vacío
wisun socket_close N
```
Salir de picocom (`Ctrl+A`, `Ctrl+X`) y `sudo systemctl start gt-mesh`.

**Resultado esperado:** `socket_read` muestra `OK|LANUBIA|900|CR-00xx`. **Copia la salida exacta**
(con todo lo que imprime alrededor) y muéstrasela al usuario: con eso se ajusta el parser de la tarea 3.
Si no aparece en el socket cliente, prueba también `socket_read` en los otros sockets que haya abierto
`udp_client` (p. ej. el servidor UDP) y revisa si la respuesta salió como línea suelta sin pedirla.

### Tarea 2 — `build_payload`: generar el formato de la sección 2.2
- Reemplazar el JSON por `PUNTO|turno|Tn|Cn|sector|nombre|referencia|detalle`, con el mapeo 2.3 y la limpieza/largo de 2.2.
- Guardar el texto generado en la base (columna nueva `payload`, `ALTER TABLE` si no existe) la primera vez, y reenviar siempre ese mismo texto.
- `CENTER_IP` por defecto en `mesh.py:36` → `fd12:3456::b635:22ff:fe98:2361` (hoy tiene `…d0df`). Que la dirección viva en un solo lugar (`gt.env`).

### Tarea 3 — Confirmaciones (`find_confirmation` / `scan_confirmations`)
- Reconocer `OK|LANUBIA|n|CR-xxxx` y `ERR|LANUBIA|n|motivo` (sección 2.4), con base en la salida real de la tarea 1.
- Estado nuevo `rejected` para `ERR`: sin reintentos, motivo en `last_error`, visible en el panel de la Pi.
- `Console.command()` no debe tirar lo que llegó entre comandos: antes del `reset_input_buffer()`, leer
  lo pendiente y pasarlo por el detector de confirmaciones.
- `PATCH /api/reports/{id}` con `status=resuelto` **no** debe llenar `confirmed_at` (ese campo es solo "el centro confirmó").

### Tarea 4 — Número de socket
- Primer patrón de `SOCKET_RE`: `r"Socket created:\s*(\d+)"`.
- Quitar el barrido 1..160 en el caso normal; si `udp_client` falla de verdad ("Failed to allocate socket"),
  cerrar solo los sockets que la propia Pi abrió (guardar sus números) y nunca el servidor UDP del radio.

### Tarea 5 — Reintentos que nunca abandonan y no saturan la malla
- Sin confirmación: reintento a **1 min y luego cada 2 min**, para siempre. Nunca dejar de transmitir por número de intentos. (Antes, 1, 2, 4, 8 y 10 min. Se acortó el 8-dic-2026 porque, cuando volvía la ruta, el reporte esperaba hasta 6 min más. El tráfico sigue limitado por el reporte único en vuelo).
- Con un OK del centro, o cuando el radio vuelve a Operational, los reportes que esperaban su reintento salen de inmediato.
- **Vigilante del enlace** (defectos 40 y 41 del Documento 2, 8-dic-2026): si el radio pasa 8 min fuera de Operational (20 min en los pasos 1–2) o 8 min enviando sin ningún OK del centro, la Pi le ordena `wisun disconnect` + `wisun join_fan11`. Mínimo 10 min entre reuniones, y luego 20 y 40 min si siguen sin llegar OK. `/api/health` muestra `rejoins`, `last_rejoin_at`, `last_rejoin_reason` y `last_ok_at`.
- `MAX_ATTEMPTS` solo cambia la etiqueta (p. ej. "sin confirmación tras muchos intentos"), **no** impide el envío.
- Como máximo **1 reporte en vuelo** a la vez (enviar, esperar respuesta hasta ~20 s, luego el siguiente). El enlace es lento (2–4 s por paquete).
- Orden de envío: más antiguo primero; los nuevos no deben quedar detrás de uno que nunca confirma (alternar).

### Tarea 6 — Recuperar los reportes atascados
Con confirmación del usuario, volver a poner en cola NUBIA-000001…000006:
```sql
UPDATE reports SET sync_state='pending', sync_attempts=0, sync_after=<ahora>, last_error=NULL
WHERE sync_state IN ('failed','sent');
```
(usar los nombres de columna reales de `/opt/gt/data/gt.db`; respaldar la base antes).

### Tarea 7 — Simulador y prueba automática al formato real
`mesh_sim.py` y `mesh-selftest.sh` deben imitar el firmware real (`[Socket created: N]`) y contestar como el
centro (`OK|LANUBIA|n|CR-0001` / `ERR|…`). La prueba debe fallar si no hay confirmación.

### Tarea 8 — Prueba de extremo a extremo
1. `sudo systemctl restart gt-mesh` (con permiso del usuario).
2. Desde un celular en la red `RED-EMERGENCIA-GT01`, enviar un reporte por el portal.
3. En la Pi: el reporte pasa a `synced` con `remote_id = CR-xxxx`.
4. El usuario confirma en el panel del centro (http://localhost:8080 en el PC) que apareció como "sin ver" y que llegó desde `fd12:3456::4e97:a1ff:fe68:d0de`.
5. Revisar que NUBIA-000001…000006 también llegaron (cada uno con su `CR-`).

**Al terminar:** escribe en la Pi un resumen corto (qué archivos cambiaste, cómo revertir, resultado de la
tarea 8) para que el usuario lo traiga de vuelta al centro.

---

## 5. Lo que hace el equipo del centro (no es tarea de la Pi)

- **Ya hecho:** el centro acepta `C0` (sin dato de personas) y el sector como texto libre; responde `OK|…|CR-xxxx` / `ERR|…`.
  Probado con `LANUBIA|6|T1|C0|Bloque_H|Sin_nombre|Frente_a_la_tienda|Persona_herida_en_la_pierna` → `OK|LANUBIA|6|CR-0010`.
- **Firewall del centro:** `ufw` está inactivo, así que no bloquea los reportes. La regla
  `allow in on tun0 port 1234/udp` ya quedó guardada por si algún día se activa.
- El panel del centro solo marca cada reporte como **"Visto"**; por ahora ese "visto" **no** se le avisa
  a la Pi (no hay mensaje de vuelta aparte del `OK`). El `OK` significa "el centro lo recibió y guardó".
