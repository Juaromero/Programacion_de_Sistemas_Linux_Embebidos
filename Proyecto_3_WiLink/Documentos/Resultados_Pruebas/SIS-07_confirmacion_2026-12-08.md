# WL-SIS-07 — De «Enviar» a confirmado (8-dic-2026)

Reportes creados en la Pi con `curl` a la API local (igual que el portal), uno cada 20 s, con `X-Real-IP` distinto para no chocar con el límite de 5 por celular. Tiempo = `confirmed_at − created_at` en la base de la Pi (las dos horas son del mismo reloj de la Pi, así que su atraso no afecta). Ruta: d0de → d117 → centro (2 saltos), en el salón.

Salida en la Pi:
```
NUBIA-000042 SIS-07 prueba 1 | 9.0 s      (corrida interrumpida)
NUBIA-000043 SIS-07 prueba 2 | 6.0 s
NUBIA-000044 SIS-07 prueba 1 | 8.0 s      (corrida 1)
NUBIA-000045 SIS-07 prueba 2 | 11.0 s
NUBIA-000046 SIS-07 prueba 3 | 8.0 s
NUBIA-000047 SIS-07 prueba 4 | 10.0 s
NUBIA-000048 SIS-07 prueba 5 | 7.0 s
NUBIA-000049 SIS-07 prueba 6 | 10.0 s
NUBIA-000050 SIS-07 prueba 7 | 6.0 s
NUBIA-000051 SIS-07 prueba 8 | 9.0 s
NUBIA-000052 SIS-07 prueba 9 | 6.0 s
NUBIA-000053 SIS-07 prueba 10 | 8.0 s
NUBIA-000054 SIS-07 prueba 1 | 9.0 s      (corrida 2)
NUBIA-000055 SIS-07 prueba 2 | 6.0 s
NUBIA-000056 SIS-07 prueba 3 | 10.0 s
NUBIA-000057 SIS-07 prueba 4 | 7.0 s
NUBIA-000058 SIS-07 prueba 5 | 10.0 s
NUBIA-000059 SIS-07 prueba 6 | 6.0 s
NUBIA-000060 SIS-07 prueba 7 | 9.0 s
NUBIA-000061 SIS-07 prueba 8 | 6.0 s
NUBIA-000062 SIS-07 prueba 9 | 9.0 s
NUBIA-000063 SIS-07 prueba 10 | 6.0 s
```

**Resultado: cumple.** 22 de 22 confirmados; dos corridas completas de 10 de 10. Tiempo entre 6 y 11 s (promedio 8,0 s), frente al límite TBD-2 = 120 s. En el centro: radicados CR-0044 en adelante, sin duplicados ni avisos de turnos faltantes (registro `IT-05_salon_pruebaB_centro_2026-12-08.log`).
