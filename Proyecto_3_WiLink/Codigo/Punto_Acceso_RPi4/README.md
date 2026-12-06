# Punto de acceso (Raspberry Pi 4) — punto GT01 «LaNubia»

Copia del 2026-12-05 (después de las tareas 1–6 y T7). La carpeta `raiz/` replica las rutas
reales de la Pi: `raiz/opt/gt/app/main.py` va en `/opt/gt/app/main.py`, y así con todo.

**Pendiente:** la API deja leer el sector y la descripción de los reportes sin iniciar sesión
(defecto 37 del Documento 2; hallazgos 8 a 10 de `docs/estado-gt-wilink-2026-12-05.md`).
Plan: `docs/tarea-pi-privacidad-panel-2026-12-05.md`, sin confirmar si ya se aplicó en la Pi.

## Qué hay

| Ruta en la Pi | Qué es |
|---|---|
| `/opt/gt/app/main.py` | Backend FastAPI: portal, API, panel por organismo, límites de reportes y de login |
| `/opt/gt/app/situaciones.py` | Organismos, situaciones y su código `Tn` (fuente única para backend y radio) |
| `/opt/gt/app/mesh.py` | Puente UART → radio Wi-SUN: arma el mensaje del contrato, envía y procesa `OK`/`ERR` |
| `/opt/gt/app/sync.py` | Sincronización por `GT_SYNC_URL` (servicio `gt-sync`, deshabilitado) |
| `/opt/gt/tools/gt-ap-mode.sh` | Cambia `wlan0` entre punto de acceso y cliente (`ap` / `client` / `status`) |
| `/opt/gt/tools/cambiar_claves.py` | Cambia las contraseñas del panel (getpass, solo guarda el hash) |
| `/opt/gt/tools/mesh-selftest.sh`, `mesh_sim.py` | Autoprueba y simulador del radio |
| `/usr/local/bin/wisun-cli` | Envía comandos a la consola del radio (detiene `gt-mesh` mientras tanto) |
| `/usr/local/sbin/gt-netup.sh` | IP `192.168.50.1/24` del AP y arranque del DHCP |
| `/var/www/gt/` | Portal web (PWA) que sirve nginx |
| `/etc/nginx/sites-available/gt-portal` | nginx: portal cautivo, proxy de `/api/` y límite de reportes. Enlazar en `sites-enabled/` |
| `/etc/hostapd/hostapd.conf` | AP abierto `RED-EMERGENCIA-GT01`, canal 6, país CO |
| `/etc/dnsmasq.d/gt.conf` | DHCP `192.168.50.50–200` y DNS cautivo |
| `/etc/gt/firewall.nft` | nftables: desde `wlan0` solo DHCP, DNS, HTTP e ICMP; sin forwarding |
| `/etc/gt/gt.env` | Variables de los servicios. **Las contraseñas van como `CAMBIAR`** |
| `/etc/systemd/system/gt-*.service`, `gt-sync.timer` | Servicios del sistema |
| `/etc/NetworkManager/conf.d/90-gt-wlan0-unmanaged.conf` | NetworkManager no toca `wlan0` en modo AP |
| `/etc/systemd/journald.conf.d/50-gt-persist.conf` | Journal persistente, máximo 200 MB |
| `requirements.txt` | Paquetes Python del entorno `/opt/gt/venv` |
| `sistema.txt` | Versiones de Python, sistema y paquetes usados |
| `RESUMEN-campo-20261205.md` | Resumen de la puesta a punto (sin contraseñas) |

## Servicios

| Servicio | Arranque | Función |
|---|---|---|
| `gt-ap-boot` | enabled | Al arrancar ejecuta `gt-ap-mode.sh ap`: firewall → `hostapd` → `gt-netup` (DHCP) |
| `gt-firewall` | enabled | Carga `firewall.nft` (antes que `hostapd`) |
| `gt-backend` | enabled | uvicorn en `127.0.0.1:8000` (usuario `gt`) |
| `gt-mesh` | enabled | `mesh.py` (usuario `gt`, `/dev/ttyAMA3`) |
| `nginx` | enabled | Portal en `:80` |
| `hostapd`, `gt-netup`, `gt-dnsmasq` | disabled | Los levanta `gt-ap-boot` en orden |

## Pruebas

| Carpeta | Qué es | Cómo se corre |
|---|---|---|
| `tests/` | 59 pruebas unitarias (tabla de situaciones, `mesh.py`, API del portal y contrato con el centro), con base temporal y sin radio | `python3 -m unittest discover -s tests`. Las 20 de `test_main.py` necesitan FastAPI y httpx; sin ellas se saltan |
| `pruebas/probar_organismos.py` | Aislamiento por organismo y privacidad de la API (24 comprobaciones). **Solo contra un backend aislado** con base temporal: crea reportes | `GT_PRUEBA_URL=http://127.0.0.1:18000 GT_PRUEBA_CLAVES=/tmp/claves-prueba.json python3 pruebas/probar_organismos.py` |

`tests/apoyo.py` busca el código del centro en `../../Centro_PC` (cambiable con `WILINK_CENTRO_DIR`).

## No incluido (a propósito)

- `/opt/gt/venv`: se recrea con `python3 -m venv /opt/gt/venv` y `pip install -r requirements.txt`.
- `/opt/gt/data` (base `gt.db`, estado del radio): contiene datos personales de los reportes y hashes de contraseñas.
- Respaldos `*.bak*`, contraseñas (`~/claves-wilink.txt`), `hostapd.conf.bak-wpa2` y los perfiles Wi-Fi de
  NetworkManager/netplan (tienen claves de redes).

## Instalar en una Pi nueva (resumen)

1. Debian 13 con `hostapd`, `dnsmasq-base`, `nginx`, `nftables`, `iw`, `network-manager`, `python3-venv`.
2. Usuario de sistema `gt`; copiar `raiz/` sobre `/`; `chown -R gt:gt /opt/gt/data` (se crea al arrancar).
3. `python3 -m venv /opt/gt/venv && /opt/gt/venv/bin/pip install -r requirements.txt`.
4. Completar `/etc/gt/gt.env` (contraseñas `CAMBIAR`) y dejarlo `root:gt 640`.
5. `ln -s /etc/nginx/sites-available/gt-portal /etc/nginx/sites-enabled/` y quitar `default`.
6. `systemctl daemon-reload && systemctl enable gt-ap-boot gt-firewall gt-backend gt-mesh nginx`.
7. Cambiar las contraseñas del panel: `sudo -u gt /opt/gt/venv/bin/python /opt/gt/tools/cambiar_claves.py`.

> `main.py` trae contraseñas por defecto para crear los 4 usuarios si no existen. Ya no son las que usa esta Pi,
> pero en una instalación nueva hay que cambiarlas enseguida con `cambiar_claves.py`.

## Documentos (`docs/`)

| Archivo | Qué es |
|---|---|
| `MANUAL-wilink-corregido.md` | Manual de la Pi revisado contra el centro (sin contraseñas) y actualizado con las tareas del 5-dic. **Usar este.** |
| `arquitectura-accespoint.md` | Contrato Pi ↔ centro (formato, `T1`–`T7`, respuestas `OK`/`ERR`) y tareas 1–8 del 2026-12-04 |
| `arquitectura-accespoint.diagnostico-original.md` | Diagnóstico inicial de la Pi |
| `RESUMEN-centro-v2-20261204.md` | Resumen de la integración con el centro v2, **corregido con los datos del centro** (usar este). `raiz/opt/gt/RESUMEN-centro-v2-20261204.md` es el original que quedó en la Pi |
| `estado-gt-wilink-2026-12-05.md` | Estado de la Pi al cierre del 5-dic: servicios, historial y hallazgos de la revisión de código con su estado |
| `tareas-pi-2026-12-05.md` | Plan de puesta a punto para campo (tareas 1–6) |
| `tarea-pi-T7-2026-12-05.md` | Código `T7` "Seguridad / Policía" |
| `tarea-pi-privacidad-panel-2026-12-05.md` | Plan para cerrar las fugas de privacidad de la API y para que el panel de organismos avise solo. Sin confirmar si ya se aplicó |

