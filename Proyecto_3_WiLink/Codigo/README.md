# Código fuente — Proyecto 3: WiLink

| Carpeta | Contenido | Dónde corre |
|---|---|---|
| [`Firmware_EFR32FG25/`](Firmware_EFR32FG25/) | Proyectos de Simplicity Studio (`centro_rcp_kit`, `nodo_socket`) e imágenes `.s37` con `SHA256SUMS` | Radio del kit (BRD4270B) y módulos WS8858FLS |
| [`Centro_PC/`](Centro_PC/) | `centro.py` (receptor UDP + panel web), `formato.py`, `almacen.py`, `red.py`, `receptor.py`, `ver.py`, `probar.py` y el panel `web/` | PC con Linux del centro de mando |
| [`Configuracion/`](Configuracion/) | `cpcd.conf`, `wsbrd.conf` y servicios `systemd` (`cpcd.service` + complemento de `wisun-borderrouter.service`) | PC del centro |
| [`Scripts/`](Scripts/) | `wisun_nodos.py`, `revisar.sh`, `tiempo_union.py`, `medir_alcance.py` | PC del centro |
| [`Punto_Acceso_RPi4/`](Punto_Acceso_RPi4/) | Portal y cola del punto de encuentro | Raspberry Pi 4 — *pendiente de subir* |

**No se versionan:** `reportes.db`, `/root/.cpcd/binding.key`, llaves privadas, contraseñas ni las carpetas `autogen/`, `cmake_gcc/` y `build/` de Simplicity Studio (se regeneran desde el `.slcp`).
