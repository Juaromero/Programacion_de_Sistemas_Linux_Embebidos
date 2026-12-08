# IT-05 / WL-SIS-04 — Prueba A en el salón: caída del padre del d0de (8-dic-2026)

**Montaje:** centro (PC + kit), d117, d0df y d0de con la Pi, todos en el mismo salón. La Pi ya tiene el vigilante (`mesh.py` nuevo, instalado ~16:15). Los radios tienen el firmware `registro-300s`. Los reportes se crearon en la Pi con `curl` a su API local, igual que el portal.

| Hora | Evento |
|---|---|
| 16:28:50 | d0df se une, directo al centro |
| ~16:32:25 | d0de toma como padre al d0df (alterno: d117) |
| 16:34:56 | A1 (antes del corte) llega al centro: **CR-0041**, turno 39, OK en el mismo segundo |
| ~16:39 | Se desenchufa el d0df (padre del d0de) y se crea A2 en la Pi |
| 16:39–16:42 | Ningún mensaje del d0de en el centro |
| **16:42:55** | d0de se registra **directo con el centro** (ARO, `lifetime:2220`); alterno: d117 |
| **16:46:54** | A2 llega al centro: **CR-0042**, turno 40, OK en el mismo segundo |

**Resultado:**
- **El radio cambió de padre solo, ~4 min después del corte.** En el salón, con el centro y el d117 a pocos metros, el stack sí detectó la caída. En campo (pruebas 1 y 2) no lo hizo en 10–36 min. La diferencia probable es que aquí tenía alternos con muy buena señal.
- **El reporte llegó ~8 min después del corte.** De esos, ~4 min fueron de espera de la ruta y ~4 min de espera del reintento de la Pi (1, 2, 4 min), aunque la ruta ya había vuelto a las 16:42:55.
- **El vigilante no tuvo que actuar:** el OK llegó antes de los 8 min sin respuesta. Sin duplicados.
- **WL-SIS-04 (recuperación sola ≤ 10 min): cumple en el salón.** WL-SIS-07 (≤ 120 s): no cumple (~8 min).

**Mejora pendiente (no aplicada):** cuando el radio vuelve a tener ruta, el reporte no debería esperar el reintento de hasta 10 min. Opciones: limitar la espera entre reintentos a 1–2 min mientras el radio esté en Operational, o reintentar en cuanto cambie el padre o la unión.

Evidencia: `IT-05_salon_pruebaA_2026-12-08_red.log` (cambios de padre en el centro) y `IT-05_prueba2_centro_2026-12-08.log` (llegada al centro, 16:34:56 y 16:46:54).
