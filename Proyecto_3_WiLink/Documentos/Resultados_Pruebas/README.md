# Resultados de las pruebas

Evidencia de cada prueba de la [matriz de verificación](../02_Matriz_verificacion_y_plan_de_pruebas.md), nombrada con su identificador. Cómo obtenerla: [guía de ejecución](../Guia_ejecucion_pruebas.md). Ejemplos de nombres: `UT-SBC-04_wsbrd.log`, `IT-05_antes.log`, `IT-06_panel_radicado.png`.

| Archivo | Prueba | Fecha | Resultado |
|---|---|---|---|
| [`UT-SW-07_unittest.log`](UT-SW-07_unittest.log) | Pruebas automáticas del centro (PC) | 6-dic | 53 OK + 1 fallo esperado (defecto 32) |
| [`UT-PA_unittest.log`](UT-PA_unittest.log) | Pruebas automáticas del punto (PC, no en la Pi) | 6-dic | 59 OK |
| [`SG-04_probar_organismos.log`](SG-04_probar_organismos.log) | Privacidad de la API del punto (backend aislado, código del repositorio) | 6-dic | 21/24: fallan las 3 de privacidad (defecto 37) |

| `UT-SW-05_*`, `UT-SW-06_*`, `IT-02_*`, `IT-05_*` del 7-dic | Código en el detalle, segundo receptor, 100 pings, multisalto | 7-dic | Ver Documento 2, 4.1 |
| `Registro_fallas_2026-12-07.md`, `Registro_fallas_2026-12-08.md` | Registro de fallas de campo y salón | 7 y 8-dic | Ver defectos 38 a 42 |
| `IT-05_*_2026-12-08*`, `vigilante_*` | Recuperación, pruebas A y B del salón, vigilante del punto | 8-dic | Documento 2, 4.8 |
| `IT-01_*`, `IT-07_*`, `IT-08_*`, `IT-11_*`, `SIS-07_*`, `SIS-08_RB-05_IS_*`, `RB-01_*`, `IS-0*` | Pruebas de sistema | 8-dic | Documento 2, 4.9 |
| `flash_*` | Grabación de firmware de cada radio | 7 y 8-dic | — |

> Pendiente: los registros de campo del 4 y 5-dic.
