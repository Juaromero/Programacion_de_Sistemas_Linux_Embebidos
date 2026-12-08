# Vigilante v2 — reintentos más cortos y revisión de compatibilidad (8-dic-2026, tarde)

## Problema
En las pruebas A y B del salón, la ruta volvió, pero el reporte esperó **4 y 6 min más**. La causa era la espera agendada entre reintentos: 1, 2, 4, 8 y 10 min. Ni la reunión ni el regreso a Operational cancelaban esa espera.

## Cambios (`05_punto_acceso/raiz/opt/gt/app/mesh.py`)
1. **Reintentos a 1 min y luego cada 2 min**, para siempre. Se configura con `GT_MESH_BACKOFF_MINUTES=1,2`. El tráfico sigue limitado: un solo reporte en vuelo, `ACK_WAIT` de 40 s, y solo con el radio en Operational.
2. **Envío inmediato cuando el radio vuelve a Operational**: tras una reunión del vigilante, una nueva unión por cuenta del stack o un arranque de la Pi. Ya existía el envío inmediato tras un OK del centro.
3. **El vigilante espera 20 min en los pasos 1–2** (buscar red, autenticarse), en lugar de 8 min. Así no corta una primera autenticación lenta lejos del centro (F8). En los pasos 3–4 siguen siendo 8 min (F9).
4. **La cuenta de "sin OK" vuelve a empezar cuando el radio regresa a Operational.** Sin esto, el vigilante podía reunirlo en seguida por los minutos que pasó fuera de la red.

## Revisión de compatibilidad
| Componente | Resultado |
|---|---|
| Centro (`receptor.py`) | Responde OK también a los duplicados (mismo turno y contenido), así que reintentar más seguido no crea reportes repetidos. |
| `main.py` (`/api/health`) | Sin cambios desde la versión 1; ya muestra `rejoins`, `last_rejoin_*` y `last_ok_at`. |
| `sync.py` / `gt-sync` | No participa: `GT_UPLINK=mesh`. |
| `gt.env` de la Pi | No fija los tiempos entre reintentos, así que se usan los nuevos sin tocar el archivo. `ACK_WAIT=40` se conserva. |
| `mesh-selftest.sh` | Compatible: la sección 4 sigue viendo `Select PAN`, y la sección 5 sigue esperando 1 min para el primer reintento. No se pudo correr en el PC (falta fastapi). |
| `mesh_sim.py` | **Corregido:** rechazaba T7 (el centro lo acepta desde el 5-dic). Ahora entiende `disconnect`/`join_fan11` y simula fallas (`GT_SIM_CONTROL`: `parent_dead`, `stuck_join`, `center_off`). |
| Docs | `arquitectura-accespoint.md`, `MANUAL-wilink-corregido.md` y `raiz/etc/gt/gt.env` (solo comentarios) actualizados. |

## Pruebas
- **Unitarias:** 81 en `tests/` pasan. Las 20 omitidas son de `main.py` y no corren porque el PC no tiene fastapi.
- **Escenarios con reloj simulado** (clase `Escenarios` en `test_mesh.py`, el bucle real de `run_once` contra un radio y un centro falsos):

| Escenario | Reunión | Entrega |
|---|---|---|
| Prueba B (centro apagado, vuelve en el min 10) | min 9,0 (8 min sin OK) | min 12,0 (≤ 2 min después de que vuelve el centro) |
| F4 en campo (padre muerto, radio en Operational) | min 8,5 | min 9,5 (~1 min después de la reunión; antes esperaba el reintento agendado) |
| Prueba A en el salón (ruta vuelve sola en el min 4) | ninguna | min 5,5 (antes, ~8) |
| F9 (atascado en el paso 4) | min 8,0 | min 9,4 |
| Primera autenticación lenta (paso 2) | no corta antes de 20 min | — |
| Centro apagado 2 h con 3 reportes | min 8, 19, 39 y 80 (espera tope 40 min) | los 3 en < 30 s al volver el centro; ~1,3 envíos/min durante la caída |

- **Extremo a extremo** (`tests/test_mesh_e2e.py`, ~75 s): `mesh.py` real por un PTY contra `mesh_sim.py`, con los tiempos acortados. Pasan los casos normal + T7, F4, F9 y centro apagado. Registro en `vigilante_e2e_simulador_2026-12-08.log`.
- **Instalador** (`para_la_pi_2026-12-08b/instalar.sh`) probado sobre una copia falsa de `/opt/gt`: instala si la Pi tiene la versión 1 y se detiene si encuentra otra.

## Pendiente
Instalar en la Pi (`para_la_pi_2026-12-08b.tar.gz`) y repetir la prueba B en el salón: con el centro de vuelta, el reporte debería llegar en ≤ 2 min.
- 17:41: **v2 instalada y verificada en la Pi.** `sha256 /opt/gt/app/mesh.py` = 1298ac46b3ef8c46… (igual al paquete), `gt-mesh` active, `pending_delivery` 0. (Un primer intento de `scp` falló porque se ejecutó dentro de la Pi y no en el otro PC.)
