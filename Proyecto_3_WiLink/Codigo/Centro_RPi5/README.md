# Software del centro de recepción (Raspberry Pi 5)

> Pendiente de subir.

| Archivo | Qué hace |
|---|---|
| `centro.py` | Programa principal: receptor UDP 1234 + panel web (8080) en un solo proceso |
| `receptor.py` | Recibe, interpreta, guarda, responde OK/ERR y avisa de turnos faltantes |
| `formato.py` | Formatos aceptados, códigos T/C/S, sectores, prioridades y radicados `CR-0001` |
| `almacen.py` | Base SQLite: tablas, regla de duplicados, migraciones y estados |
| `red.py` | Radios conectados ahora (wsbrd por D-Bus + ping cada 60 s) |
| `panel.html` | Panel de Bomberos |
| `ver.py` | Ver lo guardado desde la terminal |
| `probar.py` | Simula un punto de acceso: 11 mensajes de prueba |
