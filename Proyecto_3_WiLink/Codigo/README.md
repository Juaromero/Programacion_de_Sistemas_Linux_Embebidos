# Código fuente — Proyecto 3: WiLink

> **Pendiente:** subir los códigos. Esta es la organización prevista.

| Carpeta | Contenido | Dónde corre |
|---|---|---|
| [`Firmware_EFR32FG25/`](Firmware_EFR32FG25/) | Proyectos de Simplicity Studio (`.slcp`, `config/`, `main.c`, `app*.c/.h`) e imágenes `.s37` con `SHA256SUMS` | Radio del kit (BRD4270B) y módulos WS8858FLS |
| [`Centro_PC/`](Centro_PC/) | `centro.py`, `receptor.py`, `formato.py`, `almacen.py`, `red.py`, `panel.html`, `ver.py`, `probar.py` | PC con Linux del centro de mando |
| [`Punto_Acceso_RPi4/`](Punto_Acceso_RPi4/) | Portal cautivo `RED-EMERGENCIA-GT01` y cola de reportes | Raspberry Pi 4 |
| [`Configuracion/`](Configuracion/) | `cpcd.conf`, `wsbrd.conf`, fragmento de `config.txt` de la Pi 4, servicios `systemd` | PC del centro / Raspberry Pi 4 |
| [`Scripts/`](Scripts/) | `wisun_nodos.py`, `medir_alcance.py` y utilidades de bring-up, factory reset e instrumentación | PC del centro |

**No se versionan:** `reportes.db`, `/root/.cpcd/binding.key`, llaves privadas, contraseñas ni las carpetas `autogen/` y `build/` de Simplicity Studio.
