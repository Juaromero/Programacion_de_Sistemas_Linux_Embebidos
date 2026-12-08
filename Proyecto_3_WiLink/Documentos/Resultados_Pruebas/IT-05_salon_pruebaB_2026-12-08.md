# Prueba B en el salón: el vigilante de la Pi reúne al d0de (8-dic-2026)

**Objetivo:** ver actuar al vigilante de `mesh.py` en la Pi real. Se detuvo el programa del centro (`centro.py`) para que ningún reporte recibiera OK. La red Wi-SUN siguió funcionando.

**Montaje:** centro (PC + kit), d117 y d0de con la Pi en el mismo salón; d0df desenchufado. Vigilante con los valores por defecto: 8 min sin OK y 10 min mínimo entre reuniones.

| Hora | Evento |
|---|---|
| 16:46:54 | Último OK antes de la prueba (A2, CR-0042) |
| 16:48:13 | Se detiene `centro.py` (puerto 1234 cerrado; el panel 8080 también se apaga, porque lo sirve el mismo programa) |
| ~16:54 | Se crea B1 en la Pi; primer envío sin OK. Empieza la cuenta del vigilante |
| **17:02:32** | **El vigilante actúa** (~8 min después): el d0de borra sus rutas (`transit expire`) y envía su baja (ARO), igual que el d117 con `wisun disconnect` a las 15:48 |
| **17:03:25** | **El d0de vuelve a unirse**, por el d117 (53 s después de salir) |
| 17:03:40 | Se arranca de nuevo `centro.py` |
| 17:06 | `revisar.sh` muestra al d0de y al d117 como "no responden" (pings con límite de 3 s). Medido con un límite de 10 s: d0de 0,4–0,9 s; d117 11–12 s. A las 17:08, d117 ya en 0,3 s: lentitud momentánea |
| **17:09:41** | **B1 llega al centro: CR-0043**, turno 41, OK en el mismo segundo. Sin duplicados |

**Resultado: cumple.** Sin respuesta del centro, el vigilante sacó al d0de de la red y lo volvió a unir solo, sin reiniciar la Pi, a los ~8 min de lo previsto. La reunión tardó 53 s y conservó las claves (no repitió la autenticación).

**Observaciones:**
- Entre la vuelta de la ruta y la entrega pasaron ~6 min (17:03:25 → 17:09:41), porque el reporte esperaba su reintento (1, 2, 4, 8 min). Pasó lo mismo en la prueba A. **Mejora pendiente:** después de una reunión o de un cambio de unión, reintentar de inmediato, y limitar la espera entre reintentos mientras el radio esté en Operational.
- **Journal de la Pi** (`IT-05_salon_pruebaB_2026-12-08_pi.log`; reloj de la Pi +13:16:08). Confirma:
  - Primer envío del B1 a las 16:54:28: intento 1 a las 03:38:20 de la Pi.
  - Intentos 2–4 sin OK.
  - `VIGILANTE: 8 min enviando sin ningun OK del centro` a las 17:02:32 (03:46:24 de la Pi), es decir 8 min 4 s después del primer envío.
  - `disconnect` → `[Disconnecting]`, y `join_fan11` → `[Connecting to "WILINK"]` 4 s después.
  - Paso 3 → paso 4 (17:03:07) → Operational y socket nuevo (17:03:32).
  - El intento 5 sale solo a las 17:09:43, por la espera de 8 min agendada en el intento 4, y recibe OK (CR-0043) en 5 s.
- En la Pi, la espera por respuesta (`ACK_WAIT`) es 40 s (configurada en `/etc/gt/gt.env`); en el código, el valor por defecto es 20 s.

Evidencia: `IT-05_salon_pruebaB_2026-12-08_red.log` (salida y nueva unión vistas en el centro) y `IT-05_salon_pruebaB_centro_2026-12-08.log` (llegada del B1).
