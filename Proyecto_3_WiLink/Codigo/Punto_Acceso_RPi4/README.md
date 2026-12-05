# Punto de acceso (Raspberry Pi 4) — punto GT01 «LaNubia»

> Pendiente de subir. Organización prevista, según lo que hoy corre en la Pi:

| Archivo previsto | En la Pi | Qué hace |
|---|---|---|
| `app/main.py` | `/opt/gt/app/main.py` (servicio `gt-backend`) | API del portal y panel de la Pi |
| `app/mesh.py` | `/opt/gt/app/mesh.py` (servicio `gt-mesh`) | Cola → consola UART del radio → espera del `OK` del centro, con reintentos |
| `web/` | `/var/www/gt/` | Portal del ciudadano (`app.js`, `sw.js`) |
| `tools/mesh-selftest.sh`, `tools/mesh_sim.py` | `/opt/gt/tools/` | Autoprueba aislada con simulador del radio y del centro |
| `config/gt.env.ejemplo` | `/etc/gt/gt.env` | Variables (`GT_MESH_ACK_WAIT`, `CENTER_IP`…), **sin contraseñas** |
| `config/*.service` | `/etc/systemd/system/` | Servicios `gt-backend` y `gt-mesh` |

Protocolo con el centro en el [Documento 3](../../Documentos/03_Protocolo_Punto_Centro.md). No subir la base `gt.db`, los `.bak-*` ni las contraseñas.
