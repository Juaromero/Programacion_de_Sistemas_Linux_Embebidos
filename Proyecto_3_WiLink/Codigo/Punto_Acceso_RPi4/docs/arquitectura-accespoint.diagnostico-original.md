# GT01 "LaNubia": cómo se envían los reportes al centro de recepción

Revisión hecha directamente en la Raspberry Pi **WiLink** el 2026-12-04 (≈15:05, hora Colombia).
Todo lo de abajo sale del código y la configuración instalados y de los logs y la base de datos en ese momento.

---

## 1. Resumen

| Pregunta | Respuesta |
|---|---|
| ¿Cómo sale un reporte hacia el centro? | Por **UDP sobre la malla Wi-SUN**. La Pi no tiene interfaz de red Wi-SUN: el proceso `gt-mesh` le escribe comandos de texto al módulo radio por **UART3** (`/dev/ttyAMA3`, 115200 8N1) y el módulo lo transmite. |
| ¿A dónde? | `fd12:3456::b635:22ff:fe98:2361`, puerto UDP **1234** (Border Router del centro). |
| ¿El nodo radio está unido a la malla? | **Sí.** `join_state = Operational (5)`, IPv6 del nodo `fd12:3456::4e97:a1ff:fe68:d0de`. |
| ¿Los mensajes se escriben en el radio? | **Sí.** El módulo acepta cada `socket_write` sin error. |
| ¿El centro confirmó alguno? | **No, ninguno.** 6 reportes creados y 0 confirmados (`delivered: 0`). |
| Estado de la cola | 5 reportes en `failed` ("máximo de intentos alcanzado") y 1 en `sent`, que está reintentando. |

**Conclusión:** la mitad local funciona (portal, API, cola, enlace UART, unión a la malla). La entrega **no se puede verificar**: no llega, o no se detecta, ninguna confirmación del centro. Además hay un error que deja los reportes **atascados para siempre** después de 12 intentos (sección 6).

---

## 2. Arquitectura general

```mermaid
flowchart LR
    subgraph Celulares["Celulares (Wi-Fi abierto)"]
        U[Navegador / PWA]
    end

    subgraph Pi["Raspberry Pi 4 · WiLink (GT01)"]
        direction TB
        H[hostapd<br/>wlan0 · RED-EMERGENCIA-GT01<br/>192.168.50.1/24]
        D[gt-dnsmasq<br/>DHCP .50-.200 + DNS comodín]
        N[nginx :80<br/>portal /var/www/gt<br/>portal cautivo]
        B[gt-backend<br/>FastAPI · 127.0.0.1:8000]
        DB[(SQLite<br/>/opt/gt/data/gt.db)]
        M[gt-mesh<br/>mesh.py]
        S[/mesh-status.json/]
        F[gt-firewall<br/>nftables gtfw]
    end

    R[Módulo Silent Smart<br/>EFR32FG25 · firmware SoC Socket<br/>nodo Wi-SUN]
    BR[Border Router / centro de recepción<br/>fd12:3456::b635:22ff:fe98:2361 :1234]

    U -- DHCP/DNS --> D
    U -- HTTP --> N
    N -- /api/* --> B
    B <--> DB
    M <--> DB
    M --> S
    B -. lee .-> S
    M -- "UART3 /dev/ttyAMA3<br/>comandos 'wisun ...'" --> R
    R -- "UDP sobre Wi-SUN (6LoWPAN/IPv6)" --> BR
    BR -. "confirmación (esperada)" .-> R
```

### Redes de la Pi

| Interfaz | Dirección | Uso |
|---|---|---|
| `wlan0` | 192.168.50.1/24 | Punto de acceso público (hostapd). **Red abierta, sin contraseña** desde hoy. |
| `eth0` | 192.168.3.50/24 + `fe80::dea6:32ff:febf:a9e` | Red de gestión (SSH). |
| UART3 (`/dev/ttyAMA3`) | GPIO4 = TX (pin 7), GPIO5 = RX (pin 29) | Consola del radio Wi-SUN. `config.txt`: `enable_uart=1`, `dtoverlay=disable-bt`, `dtoverlay=uart3`. |

No hay forwarding entre `wlan0` y `eth0`: los celulares solo ven el portal local.

---

## 3. Servicios (systemd)

| Unidad | Estado | Qué hace |
|---|---|---|
| `hostapd` | enabled / active | AP Wi-Fi en `wlan0`, canal 6, 2.4 GHz, país CO, máx. 64 clientes. |
| `gt-ap-boot` | enabled / active | Al arrancar ejecuta `gt-ap-mode.sh ap`: saca `wlan0` de NetworkManager y (re)inicia hostapd, `gt-netup` y `gt-firewall`. |
| `gt-netup` | disabled (lo arranca `gt-ap-boot`) | Pone 192.168.50.1/24 en `wlan0`, desactiva forwarding y reinicia `gt-dnsmasq`. |
| `gt-firewall` | disabled (lo arranca `gt-ap-boot`) | Carga `/etc/gt/firewall.nft`. Desde `wlan0` solo permite DHCP, DNS, HTTP y ping; bloquea SSH y el resto; no hay forward. **Está cargado ahora.** |
| `gt-dnsmasq` | enabled / active | DHCP 192.168.50.50–200, DNS `address=/#/192.168.50.1` (todo resuelve a la Pi), opción 114 de portal cautivo. |
| `nginx` (sitio `gt-portal`) | active | Sirve la PWA, redirige las URLs de detección de portal cautivo (Android/iOS/Windows) y hace proxy de `/api/` a `127.0.0.1:8000`. |
| `gt-backend` | enabled / active | `uvicorn main:app`, usuario `gt`, solo puede escribir en `/opt/gt/data`. |
| `gt-mesh` | enabled / active | `mesh.py`: puente cola → UART → radio. `Restart=always`. |
| `gt-sync` + `gt-sync.timer` | timer **disabled** | Ruta alternativa por HTTP (`sync.py`). Solo actúa si `GT_UPLINK=http`. Hoy no se usa (`GT_UPLINK=mesh`). |

Configuración común: `/etc/gt/gt.env` (dueño root, grupo `gt`, permisos 640).

---

## 4. Recorrido de un reporte, paso a paso

```mermaid
sequenceDiagram
    autonumber
    participant Cel as Celular
    participant API as gt-backend (FastAPI)
    participant DB as SQLite (reports)
    participant GM as gt-mesh
    participant Nodo as Radio Wi-SUN (UART)
    participant C as Centro :1234

    Cel->>API: POST /api/reports {tipo, descripcion, sector, ...}
    API->>DB: INSERT id=NUBIA-00000N, sync_state='pending'
    API-->>Cel: 201 {id, delivery:"en_cola"}

    loop cada 5 s (GT_MESH_POLL_SECONDS)
        GM->>DB: recover_stale_sent(): 'sent' de más de 45 s → 'pending', intentos+1
        GM->>Nodo: wisun get wisun
        Nodo-->>GM: join_state = Operational (5), ip_address_global = ...
        alt sin socket abierto
            GM->>Nodo: wisun udp_client
            Nodo-->>GM: [Socket created: N]
        end
        GM->>Nodo: wisun socket_read N   (¿confirmaciones tardías?)
        GM->>DB: hasta 5 reportes pending/failed con sync_after vencido
        GM->>Nodo: wisun socket_write N fd12:3456::b635:22ff:fe98:2361 1234 {json}
        Nodo-->>GM: (sin "[err]"/"error"/"failed")
        GM->>DB: sync_state='sent'
        Nodo-)C: datagrama UDP por la malla
        C--)Nodo: confirmación {"ok":true,"id":"NUBIA-..."} (esperada)
        GM->>Nodo: wisun socket_read N
        alt la línea trae el id y una marca positiva
            GM->>DB: sync_state='synced', remote_id, confirmed_at
        end
    end
```

### 4.1 Entrada (backend)
- `POST /api/reports` (público, sin autenticación). Valida:
  - `tipo` ∈ `R` rescate, `S` salud, `I` infraestructura, `O` otro (acepta también nombres anteriores como "emergencia" o "salud").
  - descripción de al menos 5 caracteres.
  - `priority` ∈ baja, media, alta, crítica.
- El id es correlativo, `NUBIA-000123`, a partir de la tabla `counters`.
- Se guarda con `sync_state='pending'`. El celular ve `delivery: "en_cola"` y luego `"enviado"` o `"recibido"`.

### 4.2 Formato del mensaje (`build_payload`)
JSON compacto, ASCII, **≤ 256 bytes**. Si no cabe, se recortan primero `d` y luego `sec` de a 10 caracteres:

```json
{"v":1,"id":"NUBIA-000006","p":"LaNubia","t":1796414238,"tipo":"O","sec":"Bloque_H","d":"Persona_herida"}
```

| Campo | Origen |
|---|---|
| `v` | versión del protocolo (1) |
| `id` | id del reporte |
| `p` | `GT_POINT_NAME` (LaNubia) |
| `t` | `created_at` en epoch |
| `tipo` | R/S/I/O |
| `sec` | sector o ubicación |
| `d` | descripción |

Los espacios se cambian por `_` (`GT_MESH_SPACES=underscore`) porque la consola del firmware separa los argumentos por espacios. Los saltos de línea se eliminan.

### 4.3 Comandos de consola usados

| Comando | Para qué |
|---|---|
| `wisun get wisun` | Leer `join_state` e `ip_address_global`. Solo se envía si el estado contiene "Operational". |
| `wisun udp_client` | Abrir el socket UDP. El socket se reutiliza y se cierra y reabre cada 25 ciclos (`GT_MESH_REOPEN_AFTER`). |
| `wisun socket_write <id> <ipv6> <puerto> <json>` | Enviar. |
| `wisun socket_read <id>` | Leer respuestas y buscar confirmaciones. |
| `wisun socket_close <id>` | Liberar el socket. Si `udp_client` falla, barre los sockets 1..160. |

### 4.4 Confirmación (`find_confirmation`)
Un reporte pasa a `synced` solo si una línea leída con `socket_read` contiene:
1. el **id del reporte**, y
2. una marca positiva: `"ok":true`, `"ack":true`, `"recibido":true`, `recibido`, `received`, `confirmed`, `confirmado` o `status":"ok`.

Si existe `"remote"`, `"remote_id"` o `"centro"`, ese valor se guarda como `remote_id`.

### 4.5 Reintentos (con los valores de `gt.env`)

```mermaid
stateDiagram-v2
    [*] --> pending: POST /api/reports
    pending --> sent: socket_write OK
    pending --> failed: el nodo responde error
    sent --> synced: confirmación del centro
    sent --> pending: 45 s sin confirmación (intentos+1, reenvío inmediato)
    failed --> sent: sync_after vencido e intentos < 12
    failed --> failed: intentos ≥ 12 → "máximo de intentos", +30 min, SIN reenviar
    synced --> [*]
```

- **Sin confirmación:** reenvío aproximadamente cada **49 s** (45 s de `GT_MESH_ACK_TIMEOUT` más el ciclo), sin espera creciente.
- **Error del nodo:** espera de 2^intentos minutos, con un máximo de 30.
- **Con 12 intentos o más:** queda en `failed` y se reprograma cada 30 min, pero **no se vuelve a transmitir** (sección 6.1).

---

## 5. Estado observado

### `mesh-status.json` (lo publica `gt-mesh`)
```
link=up  join_state=Operational (5)  ip=fd12:3456::4e97:a1ff:fe68:d0de
center=fd12:3456::b635:22ff:fe98:2361:1234  socket=26
sent=8  delivered=0  failed=9  last_ok_at=null
```

### Cola (`reports`)
| id | creado (UTC) | tipo | estado | intentos | último error |
|---|---|---|---|---|---|
| NUBIA-000006 | 19:57 | O | sent | 7 | sin confirmación del centro |
| NUBIA-000005 | 18:32 | I | failed | 15 | máximo de intentos alcanzado |
| NUBIA-000004 | 18:04 | S | failed | 16 | máximo de intentos alcanzado |
| NUBIA-000003 | 17:52 | R | failed | 17 | máximo de intentos alcanzado |
| NUBIA-000002 | 17:48 | R | failed | 17 | máximo de intentos alcanzado |
| NUBIA-000001 | 17:19 | S | failed | 17 | máximo de intentos alcanzado |

### Historia del día (journal de `gt-mesh`, hora local)
- **12:06–12:19** — Varios reinicios. La IP del centro cambia de `…da7a:3bff:fe3d:ca11` a `…b635:22ff:fe98:2361` a las 12:19.
- **12:29–12:3x** — `udp_client` responde en bucle `Failed to allocate socket`: la tabla de sockets del firmware estaba llena. Después de esto se agregó el barrido de sockets (`mesh.py` se modificó a las 12:41).
- **13:25–13:42** — Ciclo `enviado → sin confirmación → enviado…` cada ~49 s con NUBIA-000005.
- **14:01 y 14:11** — Reinicios de la Pi. El nodo pasa de *Acquire PAN Config (3)* a *Configure Routing (4)* y llega a *Operational* en ~2 min.
- **14:13:40** — `udp_client` responde `[Socket created: 3] … [UDP Server port: 1234] UDP server socket() [4] …`. El parser no reconoce el id, se barren los 160 sockets y en el segundo intento queda el socket 26.
- **14:57 en adelante** — NUBIA-000006 se reenvía cada ~49 s sin ninguna confirmación.

---

## 6. Problemas encontrados

### 6.1 Después de 12 intentos un reporte nunca se vuelve a enviar (error, importante)
En `run_once` (`mesh.py:529-532`):
```python
if row["sync_attempts"] >= MAX_ATTEMPTS:
    mark_failed(row["id"], "maximo de intentos alcanzado")
    continue
```
Cada vez que vence `sync_after`, el reporte se vuelve a marcar `failed` con +30 min **sin transmitir**. NUBIA-000001…000005 están en ese estado y no van a salir nunca, aunque el centro empiece a responder. Esto contradice el comentario de `gt.env`: "Ningún reporte se descarta". En la práctica quedan guardados pero muertos.
**Arreglo sugerido:** con 12 intentos o más, seguir enviando pero con una espera larga (por ejemplo, cada 30 min), en lugar de saltarse el envío.

### 6.2 No se detecta ninguna confirmación (causa a confirmar)
Hay tres posibles causas, no excluyentes:
1. **El centro no responde**, o no con el formato esperado (id y `ok`/`recibido`…). Se verifica en los logs del receptor del centro.
2. **La respuesta llega a otro socket.** El firmware real, al ejecutar `udp_client`, también abre un **servidor UDP en el puerto 1234** (socket 4 en el log de las 14:13). Es probable que el centro le conteste a ese puerto, pero `mesh.py` solo lee el socket cliente. Además, el **barrido de sockets 1..160 cierra también ese servidor**.
3. **Las líneas asíncronas se descartan.** `Console.command()` llama a `reset_input_buffer()` antes de cada comando. Si el firmware imprime la recepción por su cuenta (sin `socket_read`), entre comandos, esa línea se borra sin leerse.

### 6.3 El parser del id de socket no coincide con el firmware real
El firmware responde `[Socket created: N]`, pero `SOCKET_RE` espera `socket id = N` (el formato del simulador `mesh_sim.py`). Hoy funciona solo cuando la respuesta trae **un único número**. Si trae más (como el bloque del servidor UDP), se dispara un barrido innecesario de 160 sockets (~15 s, y cierra el servidor UDP).
**Arreglo sugerido:** agregar `r"Socket created:\s*(\d+)"` como primer patrón.

### 6.4 Reenvío agresivo sin espera creciente
Sin confirmación, `recover_stale_sent` devuelve el reporte a `pending` con `sync_after = ahora`, así que se retransmite cada ~49 s. Con varios reportes en cola eso significa tráfico constante en la malla Wi-SUN, que es de bajo ancho de banda. Conviene aplicar la misma espera creciente que en `mark_failed`.

### 6.5 Diferencias menores
- `ap_clients()` (`main.py:344`) consulta `iw dev SoftAp0`, pero la interfaz es `wlan0`, así que `/api/health` siempre devuelve `clients: null`.
- `PATCH /api/reports/{id}` con `status=resuelto` llena `confirmed_at`, el mismo campo que significa "el centro confirmó". En el panel puede parecer confirmado por el centro algo que solo se resolvió localmente.
- El valor por defecto de `CENTER_IP` en `mesh.py:36` (`…4e97:a1ff:fe68:d0df`) es la IP vieja y difiere en un dígito de la del propio nodo (`…d0de`). Hoy no afecta porque `gt.env` la sobreescribe.
- El simulador (`mesh_sim.py`) y `mesh-selftest.sh` usan el formato inventado de consola (`socket id = N`, `wisun>`), no el del firmware real. La prueba pasa aunque el sistema real no confirme.

### 6.6 Seguridad (contexto)
- La red Wi-Fi está **abierta**, a pedido. El firewall limita a los clientes a DHCP, DNS y HTTP local.
- `gt.env` y `main.py` tienen las contraseñas iniciales de los usuarios `admin` y `organismo`. Si los usuarios ya se crearon en la base, cambiar `gt.env` no las cambia: hay que usar `PATCH /api/users/{username}`.
- `POST /api/reports` es público y no tiene límite de frecuencia. Desde la red abierta cualquiera puede llenar la cola, y cada reporte genera tráfico en la malla.

---

## 7. Cómo diagnosticar la entrega (pasos sugeridos)

1. **En el centro:** revisar si llegan datagramas a `:1234` desde `fd12:3456::4e97:a1ff:fe68:d0de` y qué responde el receptor.
2. **En la Pi, con trazas:** poner `GT_MESH_DEBUG=1` en `/etc/gt/gt.env` y ejecutar `sudo systemctl restart gt-mesh`. Luego `journalctl -u gt-mesh -f` muestra todo lo que entra y sale por la UART, incluida la respuesta de `socket_read`.
3. **Manual, por consola** (deteniendo `gt-mesh`, que abre el puerto en modo exclusivo):
   ```bash
   sudo systemctl stop gt-mesh
   sudo picocom -b 115200 /dev/ttyAMA3
   # wisun get wisun
   # wisun ping fd12:3456::b635:22ff:fe98:2361
   # wisun udp_client
   # wisun socket_write <id> fd12:3456::b635:22ff:fe98:2361 1234 {"v":1,"id":"PRUEBA-1"}
   # wisun socket_read <id>      (y también el socket del servidor UDP, p. ej. 4)
   sudo systemctl start gt-mesh
   ```
4. Si la respuesta aparece en el socket servidor o como línea asíncrona, ajustar `scan_confirmations` y `Console.command` (sección 6.2). Corregir también 6.1 para que los 5 reportes atascados salgan solos.

---

## 8. Archivos relevantes en la Pi

| Ruta | Contenido |
|---|---|
| `/etc/gt/gt.env` | Toda la configuración (centro, UART, reintentos, AP). |
| `/opt/gt/app/main.py` | Backend FastAPI: reportes, usuarios, salud. |
| `/opt/gt/app/mesh.py` | Puente UART → Wi-SUN, cola y confirmaciones. |
| `/opt/gt/app/sync.py` | Envío alternativo por HTTP (inactivo). |
| `/opt/gt/data/gt.db` | SQLite: `reports`, `users`, `sessions`, `counters`. |
| `/opt/gt/data/mesh-status.json` | Estado del enlace que muestra el portal. |
| `/opt/gt/tools/gt-ap-mode.sh` | Cambia `wlan0` entre AP y cliente. |
| `/opt/gt/tools/mesh_sim.py`, `mesh-selftest.sh` | Simulador del radio y prueba de extremo a extremo. |
| `/etc/hostapd/hostapd.conf` (+ `.bak-wpa2`) | AP (ahora abierto) y respaldo WPA2. |
| `/etc/dnsmasq.d/gt.conf` | DHCP/DNS del AP. |
| `/etc/gt/firewall.nft` | Reglas nftables. |
| `/etc/nginx/sites-enabled/gt-portal` | Portal y proxy de la API. |
| `/var/www/gt/` | PWA (index.html, app.js, sw.js…). |
