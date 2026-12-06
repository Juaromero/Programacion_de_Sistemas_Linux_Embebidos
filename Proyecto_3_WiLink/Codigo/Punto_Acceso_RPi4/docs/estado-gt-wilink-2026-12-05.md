# Estado del nodo GT — Raspberry Pi `WiLink`

**Equipo:** Raspberry Pi 4, Debian 13 (trixie), kernel 6.18 aarch64 · **Punto:** GT01 «LaNubia»
**Revisión de código:** 2026-12-05 (mañana) · **Estado actualizado:** al cierre del 2026-12-05 (18:08), con el [resumen de campo](../RESUMEN-campo-20261205.md)

## Resumen

- El punto de acceso **`RED-EMERGENCIA-GT01` está activo** en `192.168.50.1/24` (red abierta por diseño) y **arranca solo** al encender la Pi.
- La revisión de código de la mañana encontró 7 hallazgos. Con las tareas de campo 2 a 6 **se cerraron 5 y uno en parte** (las contraseñas por defecto de `main.py`); queda abierto el de retención y disco (solo propuesta).
- Una revisión posterior de la API encontró **dos fugas de datos sin inicio de sesión** (hallazgos 8 y 9). No hay confirmación de que se hayan corregido en la Pi; el código de este repositorio todavía las tiene.
- Todos los reportes del punto están confirmados por el centro (radicados hasta CR-0022), incluido el código T7 «Seguridad / Policía».

## Acceso

| Vía | Dirección | Notas |
|---|---|---|
| Cable Ethernet (gestión) | `wilink@fe80::dea6:32ff:febf:a9e%9` | IPv6 link-local. El IPv4 `192.168.3.50` no es alcanzable porque el PC queda en `169.254.x` (sin DHCP en el cable). |
| Wi-Fi | — | `wlan0` es el AP; no está conectada como cliente a ninguna red. |

- Autenticación por clave SSH (`id_ed25519`) para `wilink`.
- `sudo` pide contraseña: los cambios como root los ejecuta el usuario.

## Estado del punto de acceso

| Componente | Arranque | Estado |
|---|---|---|
| `gt-firewall` | enabled | activo — nftables, tabla `inet gtfw`; carga **antes** que `hostapd` |
| `gt-ap-boot` | enabled | activo — al arrancar ejecuta `gt-ap-mode.sh ap`: firewall → `hostapd` → DHCP |
| `hostapd` | disabled (lo levanta `gt-ap-boot`) | activo — SSID `RED-EMERGENCIA-GT01`, canal 6, 2.4 GHz, país CO |
| `gt-dnsmasq` | disabled (lo levanta `gt-netup`) | activo — DHCP `192.168.50.50–200`, todo el DNS resuelve a `192.168.50.1` |
| `gt-backend` | enabled | activo — FastAPI en `127.0.0.1:8000` |
| `gt-mesh` | enabled | activo — `mesh.py` con el radio d0de en `/dev/ttyAMA3`, `Operational` |
| nginx | enabled | activo — portal PWA en `:80`, proxy de `/api/` al backend |

### Historial

1. **2026-12-04 19:14** — El AP levanta correctamente al arrancar.
2. **2026-12-04 19:33** — Se vuelve a modo cliente de forma manual.
3. **2026-12-05, mañana** — La Pi arranca en modo cliente conectada a `ISIA-Lab`; el usuario reactiva el AP a mano. Revisión de código (hallazgos 1–7).
4. **2026-12-05 15:45 a 17:45** — Tareas de campo 5, 2, 3, 4 y 6 aplicadas, cada una con respaldo `.bak-20261205`.
5. **2026-12-05 16:35** — Reinicio de prueba sin cable: firewall 16:35:42 → `hostapd` 16:35:48 → AP 16:35:50. El radio volvió a `Operational` a las 16:48:55, después de reiniciar el router de borde del centro.
6. **2026-12-05 18:04** — Código T7 «Seguridad / Policía» aplicado; prueba desde el iPhone confirmada como CR-0022 (18:06).

## Arquitectura

```
Celular ──Wi-Fi abierta──> wlan0 192.168.50.1
                            ├─ dnsmasq  (DHCP + DNS cautivo)
                            ├─ nginx :80 ─┬─ /var/www/gt  (PWA)
                            │             └─ /api/ → uvicorn 127.0.0.1:8000 (main.py)
                            └─ nftables  (default-deny desde wlan0, cargado antes del AP)
mesh.py ── UART3 (/dev/ttyAMA3) ── radio Wi-SUN d0de
eth0 192.168.3.50 ── gestión (SSH)
```

## Hallazgos y su estado

| # | Severidad | Problema | Estado | Cómo se resolvió |
|---|---|---|---|---|
| 1 | Crítico | `gt-ap-mode.sh` levantaba `hostapd` y el DHCP **antes** del firewall; durante esa ventana un cliente alcanzaba SSH (22) y rpcbind (111) | ✅ Cerrado (tarea 5) | El firewall carga primero y, si falla, el AP no sube; `gt-firewall.service` con `Before=hostapd…`. Desde el iPhone, 22 y 111 no responden |
| 2 | Alto | Cuatro usuarios con contraseñas predecibles y login sin límite de intentos | ⚠️ Cerrado en parte (tarea 4) | Límite de 5 fallos en 15 min por IP y por usuario + IP; contraseñas cambiadas con `cambiar_claves.py`. Sigue pendiente: `main.py` trae contraseñas por defecto para instalaciones nuevas (son públicas en el repositorio) y no obliga a cambiarlas en el primer acceso |
| 3 | Alto | `POST /api/reports` anónimo y sin límite: un cliente podía llenar la SD | ✅ Cerrado (tarea 3) | `limit_req` en nginx y tope de 5 reportes por celular cada 10 min en el backend; el 6.º recibe 429 |
| 4 | Medio | Las sesiones no expiraban | ✅ Cerrado (tarea 4) | Sesiones de 12 h; las vencidas se borran en el siguiente login |
| 5 | Medio | Modo `client` usaba el perfil `Redmi13`, que no existe | ✅ Cerrado (tarea 6) | Usa `netplan-wlan0-Redmi13` (configurable con `GT_CLIENT_CONN`). No se probó en vivo porque apaga el AP |
| 6 | Bajo | `iw dev SoftAp0` (la interfaz es `wlan0`): el panel no mostraba los clientes | ✅ Cerrado (tarea 6) | `/usr/sbin/iw dev wlan0`; `/api/health` muestra 0 clientes sin celulares y 1 con el iPhone |
| 7 | Bajo | Reportes y sesiones crecen sin límite; no hay alerta de disco lleno | ⏳ Abierto (propuesta) | Hoy no es un riesgo real (menos de 1 KB por reporte, 21,5 GB libres y límite por celular). Propuesta: alerta con menos de 1 GB libre, archivar a CSV los reportes de más de 90 días y menos escrituras de `gt-mesh` en la SD |
| 8 | Alto | `GET /api/reports/public` devuelve, sin login, sector y descripción de hasta 100 reportes abiertos | ⏳ Abierto | Plan en [`tarea-pi-privacidad-panel-2026-12-05.md`](tarea-pi-privacidad-panel-2026-12-05.md): quitar la ruta (el portal no la usa) |
| 9 | Alto | `GET /api/reports/{id}` devuelve, sin login, sector y descripción; los ID son consecutivos y se pueden recorrer | ⏳ Abierto | Mismo plan: sin token, responder solo `id`, `delivery` y `recibido` |
| 10 | Bajo | `/api/stats` muestra a cada organismo los totales de todos | ⏳ Abierto | Mismo plan: filtrar por organismo salvo para `admin` |

**Aspectos positivos:** el firewall bloquea por defecto el tráfico desde `wlan0` hacia la gestión; cada organismo solo ve y cambia sus reportes; `mesh.py` es robusto (reintentos sin abandonar, instancia única con `flock`, manejo de excepciones en el bucle principal).

## Riesgos para campo

- **Contador de tramas tras reiniciar la Pi:** el radio puede no volver a la red hasta reiniciar el router de borde del centro (visto una vez, el 2026-12-05 a las 16:35). Mientras tanto los reportes se guardan en la Pi y no salen.
- **Reloj sin RTC:** sin internet en modo AP, la Pi arranca con la hora del último apagado. Propuesta: módulo RTC DS3231 (la Pi no tiene ruta IP a la malla para usar NTP).
- **Un solo destino:** todo va al mismo centro aunque el portal diga «Reporte enviado a Policía Nacional». El ruteo por organismo quedó aplazado.
- **Ventana automática del portal en iOS:** inconsistente; en campo conviene un cartel con `http://192.168.50.1`.

## Pendientes

- [x] Borrar la contraseña WPA2 antigua comentada en `hostapd.conf` (tarea 6; el respaldo `hostapd.conf.bak-wpa2` quedó con permisos `600`).
- [x] Hallazgos 1, 3, 4, 5 y 6.
- [x] Arranque automático del AP al encender (`gt-ap-boot` y `gt-firewall` habilitados, tarea 2).
- [ ] Hallazgos 8, 9 y 10: privacidad de la API.
- [ ] Hallazgo 2: quitar las contraseñas por defecto de `main.py` u obligar a cambiarlas en el primer acceso.
- [ ] Hallazgo 7: retención y alerta de disco.
- [ ] RTC para el reloj de la Pi.
