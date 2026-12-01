# Código fuente — Proyecto 3: WiLink

> **Pendiente:** subir los códigos. Esta es la organización prevista.

| Carpeta | Contenido | Dónde corre |
|---|---|---|
| [`Firmware_EFR32FG25/`](Firmware_EFR32FG25/) | Proyectos de Simplicity Studio (`.slcp`, `config/`, `main.c`, `app*.c/.h`) e imágenes `.s37` con `SHA256SUMS` | Radios EFR32FG25 |
| [`Centro_RPi5/`](Centro_RPi5/) | `centro.py`, `receptor.py`, `formato.py`, `almacen.py`, `red.py`, `panel.html`, `ver.py`, `probar.py` | Raspberry Pi 5 (`~/centro/`) |
| [`Punto_Acceso_RPi4/`](Punto_Acceso_RPi4/) | Portal cautivo `EMERGENCIA-LA-ENEA` y cola de reportes | Raspberry Pi 4 |
| [`Configuracion/`](Configuracion/) | `cpcd-hat.conf`, `wsbrd.conf`, fragmento de `config.txt`, conexión Wi-Fi del centro, servicios `systemd` | Raspberry Pi 5 / 4 |
| [`Scripts/`](Scripts/) | `wisun_nodos.py` y utilidades de bring-up, factory reset e instrumentación | Raspberry Pi 5 |

**No se versionan:** `reportes.db`, `/root/.cpcd/binding.key`, claves privadas, la clave del Wi-Fi ni las carpetas `autogen/` y `build/` de Simplicity Studio.
