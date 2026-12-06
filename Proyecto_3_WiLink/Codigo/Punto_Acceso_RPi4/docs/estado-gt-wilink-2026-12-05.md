# Estado del nodo GT — Raspberry Pi `WiLink`

**Fecha:** 2026-12-05 · **Equipo:** Raspberry Pi 4, Debian 13 (trixie), kernel 6.18 aarch64

## Resumen

- El punto de acceso **`RED-EMERGENCIA-GT01` está activo** en `192.168.50.1/24` (red abierta por diseño).
- DHCP, DNS del portal cautivo y firewall están en ejecución.
- La revisión del código encontró **1 hallazgo crítico y 2 altos** que conviene corregir antes de un despliegue en campo.
- Queda pendiente borrar la contraseña WPA2 antigua comentada en `hostapd.conf` (requiere `sudo`).

## Acceso

| Vía | Dirección | Notas |
|---|---|---|
| Cable Ethernet (gestión) | `wilink@fe80::dea6:32ff:febf:a9e%9` | IPv6 link-local. El IPv4 `192.168.3.50` no es alcanzable porque el PC queda en `169.254.x` (sin DHCP en el cable). |
| Wi-Fi | — | `wlan0` ahora es el AP; ya no está conectada como cliente a `ISIA-Lab`. |

- Autenticación por clave SSH (`id_ed25519`) configurada para `wilink`.
- `sudo` pide contraseña: los cambios como root los debe ejecutar el usuario.

## Estado del punto de acceso

| Componente | Estado |
|---|---|
| `hostapd` | activo — SSID `RED-EMERGENCIA-GT01`, canal 6, 2.4 GHz, país CO |
| `gt-dnsmasq` | activo — DHCP `192.168.50.50–200`, todo el DNS resuelve a `192.168.50.1` |
| `gt-firewall` | activo — nftables, tabla `inet gtfw` |
| `gt-backend` | activo — FastAPI en `127.0.0.1:8000` |
| `gt-mesh` | activo — `mesh.py` (radio por puerto serie) |
| nginx | activo — portal PWA en `:80`, proxy de `/api/` al backend |
| Arranque automático del AP | **desactivado** (`gt-ap-boot`, `hostapd`, etc. en *disabled*): tras un reinicio el AP no levanta solo |

### Historial reciente

1. **2026-12-04 19:14** — El AP levanta correctamente al arrancar.
2. **2026-12-04 19:33** — Se vuelve a modo cliente de forma manual (se detiene `hostapd`, se desactiva la exclusión de `wlan0` en NetworkManager).
3. **2026-12-05** — La Pi arranca en modo cliente conectada a `ISIA-Lab`; el usuario reactiva el AP manualmente.

## Arquitectura

```
Celular ──Wi-Fi abierta──> wlan0 192.168.50.1
                            ├─ dnsmasq  (DHCP + DNS cautivo)
                            ├─ nginx :80 ─┬─ /var/www/gt  (PWA)
                            │             └─ /api/ → uvicorn 127.0.0.1:8000 (main.py)
                            └─ nftables  (default-deny desde wlan0)
mesh.py ── puerto serie ── radio Wi-SUN
eth0 192.168.3.50 ── gestión (SSH)
```

## Hallazgos de la revisión de código

| # | Severidad | Ubicación | Problema | Corrección sugerida |
|---|---|---|---|---|
| 1 | **Crítico** | `opt/gt/tools/gt-ap-mode.sh:83-86` | El modo `ap` levanta `hostapd` y DHCP **antes** de cargar el firewall; si el firewall falla solo se emite un aviso. Durante esa ventana un cliente puede alcanzar SSH (22) y rpcbind (111). | Cargar `firewall.nft` antes de `hostapd` y abortar si falla; añadir `Before=` en `gt-firewall.service`. |
| 2 | **Alto** | `opt/gt/app/main.py:265`, login en `:740-770` | Cuatro usuarios precargados con contraseñas predecibles; el login no limita intentos. | Límite de intentos por IP/usuario y cambio obligatorio de contraseña en el primer acceso. |
| 3 | **Alto** | `opt/gt/app/main.py:561-642` | `POST /api/reports` es anónimo y sin límite de tasa; nginx no tiene `limit_req`. Un solo cliente puede llenar la SD. | `limit_req` en nginx para `/api/` y tope por IP en la aplicación. |
| 4 | Medio | `opt/gt/app/main.py:304-318` | Las sesiones no expiran. | Rechazar sesiones con más de N horas y depurarlas. |
| 5 | Medio | `opt/gt/tools/gt-ap-mode.sh:60` | `client` ejecuta `nmcli connection up Redmi13`, pero el perfil es `netplan-wlan0-Redmi13`. | Usar el nombre real del perfil. |
| 6 | Bajo | `opt/gt/app/main.py:450` | Usa `iw dev SoftAp0` (la interfaz es `wlan0`) y `iw` no está instalado: el panel no muestra clientes y el ahorro de energía del Wi-Fi no se desactiva. | Cambiar a `wlan0` e instalar `iw`. |
| 7 | Bajo | `opt/gt/app/main.py` | Reportes y sesiones crecen sin límite; no hay alerta de disco lleno. | Tarea de retención y umbral mínimo de espacio libre. |

**Aspectos positivos:** una vez cargado, el firewall bloquea por defecto el tráfico desde `wlan0` hacia la gestión; `mesh.py` es robusto (reintentos, instancia única con `flock`, manejo de excepciones en el bucle principal).

## Pendientes

- [ ] Borrar la contraseña antigua comentada (ejecutar el usuario):
  `ssh -t wilink@fe80::dea6:32ff:febf:a9e%9 "sudo sed -i '/^#wpa_passphrase=/d' /etc/hostapd/hostapd.conf"`
- [ ] Corregir hallazgo 1 (orden del firewall).
- [ ] Corregir hallazgo 3 (límite de tasa en `/api/reports`).
- [ ] Cambiar las contraseñas de los usuarios precargados y corregir hallazgo 2.
- [ ] Decidir si el AP debe levantar automáticamente al arrancar (`systemctl enable gt-ap-boot`).
- [ ] Hallazgos 4–7.
