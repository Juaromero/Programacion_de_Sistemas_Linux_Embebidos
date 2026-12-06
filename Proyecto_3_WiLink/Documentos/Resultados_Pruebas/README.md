# Resultados de las pruebas

Evidencia de cada prueba de la [matriz de verificación](../02_Matriz_verificacion_y_plan_de_pruebas.md), nombrada con su identificador. Cómo obtenerla: [guía de ejecución](../Guia_ejecucion_pruebas.md). Ejemplos de nombres: `UT-SBC-04_wsbrd.log`, `IT-05_antes.log`, `IT-06_panel_radicado.png`.

| Archivo | Prueba | Fecha | Resultado |
|---|---|---|---|
| [`UT-SW-07_unittest.log`](UT-SW-07_unittest.log) | Pruebas automáticas del centro (PC) | 6-dic | 53 OK + 1 fallo esperado (defecto 32) |
| [`UT-PA_unittest.log`](UT-PA_unittest.log) | Pruebas automáticas del punto (PC, no en la Pi) | 6-dic | 59 OK |
| [`SG-04_probar_organismos.log`](SG-04_probar_organismos.log) | Privacidad de la API del punto (backend aislado, código del repositorio) | 6-dic | 21/24: fallan las 3 de privacidad (defecto 37) |

> Pendiente: subir los registros de consola de las pruebas con radios y de campo de la arquitectura V2 (kit + PC y punto GT01).
