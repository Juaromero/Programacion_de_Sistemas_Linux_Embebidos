# Software del centro de recepción (PC con Linux)

Python 3, solo biblioteca estándar (sin `pip install`). Necesita `cpcd` y `wsbrd` corriendo (interfaz `tun0`).

| Archivo | Qué hace |
|---|---|
| `centro.py` | Programa principal: receptor UDP 1234 + panel web (8080) en un solo proceso |
| `receptor.py` | Recibe, interpreta, guarda, responde `OK`/`ERR` y avisa de turnos faltantes (también se puede correr solo, sin panel) |
| `formato.py` | Formatos aceptados (completo `\|` y corto `;`), códigos T/C/S, prioridades y radicados `CR-0001` |
| `almacen.py` | Base SQLite: tablas, regla de duplicados, migraciones y estados |
| `red.py` | Radios conectados ahora (wsbrd por D-Bus + ping cada 60 s) |
| `web/` | Panel de Bomberos (`index.html`, `app.js`, `app.css`, fuente Ubuntu Sans con su licencia) |
| `herramientas/ver.py` | Ver lo guardado desde la terminal |
| `herramientas/probar.py` | Simula un punto de acceso: envía mensajes de prueba y muestra la respuesta |
| `tests/` | Pruebas unitarias (`unittest`, sin radios): formato, almacén, receptor y centro |

## Uso

Sin `sudo`: los puertos 1234 y 8080 no lo necesitan, y con `sudo` la base quedaría a nombre del administrador.

```bash
python3 centro.py                      # UDP 1234 + panel en http://localhost:8080
python3 centro.py --pin 4321           # el panel pide un PIN
python3 centro.py --db otra.db --udp 1234 --web 8080
python3 herramientas/probar.py                      # prueba local, sin radios
python3 herramientas/ver.py [--todos]
python3 -m unittest discover -s tests   # pruebas unitarias
```

La base `reportes.db` se crea junto a `centro.py` y no se sube al repositorio.
