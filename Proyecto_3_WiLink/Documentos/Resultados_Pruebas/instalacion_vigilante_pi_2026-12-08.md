# Instalación del vigilante en la Pi (8-dic-2026, ~16:15)

Paquete `para_la_pi_2026-12-08.tar.gz` (sha256 af4ea0b6…): `mesh.py` y `main.py` nuevos, más las versiones de partida para comparar. Se pasó por SSH desde otro PC conectado a la Pi por cable Ethernet (`fe80::dea6:32ff:febf:a9e%enp8s0`, usuario `wilink`) y se instaló con `sudo sh instalar.sh`.

Resultado (salida en la Pi; su reloj está atrasado y marca 6-dic 03:04):
- Archivos completos: los 4 `OK`.
- La Pi tenía exactamente la versión de partida (sin cambios propios): `si`.
- Respaldo: `/opt/gt/app/mesh.py.antes-2026-12-08` y `/opt/gt/app/main.py.antes-2026-12-08`.
- `gt-mesh` y `gt-backend`: `active (running)`. `gt-mesh` abrió `/dev/ttyAMA3` y el socket UDP 10.
- `/api/health` → `mesh`: `link up`, `join_state Operational`, `ip fd12:3456::4e97:a1ff:fe68:d0de`, y los campos nuevos `last_ok_at null`, `rejoins 0`, `last_rejoin_at null`, `last_rejoin_reason null`.

En el centro, a las 16:06:32 llegó otra vez el turno 37 (duplicado de CR-0040) y se respondió `OK|LANUBIA|37|CR-0040`: era el reporte que la Pi tenía pendiente porque se había perdido su OK. En el centro, d0de aparece por d117 (16:07:14).

Después: `/api/health` → `"pending_delivery":0`. No queda nada por entregar.

Para volver atrás: `sudo cp /opt/gt/app/mesh.py.antes-2026-12-08 /opt/gt/app/mesh.py; sudo cp /opt/gt/app/main.py.antes-2026-12-08 /opt/gt/app/main.py; sudo systemctl restart gt-mesh gt-backend`
