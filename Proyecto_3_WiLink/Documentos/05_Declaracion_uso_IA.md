# Documento 5 — Declaración de uso de inteligencia artificial

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026

## 1. Modelo y herramienta

| Campo | Valor |
|---|---|
| Asistente | Claude (Anthropic). Claude Opus 5.5 en las sesiones del 5 y 6 de diciembre (consta en los commits). *Pendiente: confirmar los modelos de las sesiones anteriores* |
| Herramienta | **Claude Code**, con acceso a archivos, terminal, SSH a las Raspberry Pi y Simplicity Commander. Se usaron sesiones separadas para el centro (PC) y para el punto de acceso (Pi 4), coordinadas con documentos de tareas que el usuario pasaba de una a otra |
| Periodo | Del 19 de noviembre al 6 de diciembre de 2026 |
| Usuario | Integrante responsable del repositorio |

## 2. Momentos y propósitos en los que se usó la IA

| Momento | Tarea | Qué hizo la IA | Qué hicieron las personas |
|---|---|---|---|
| 19-nov | Border Router en el PC | Guió la configuración del RCP con CPC, del VCOM del kit, de `cpcd` y de `wsbrd`, e interpretó los errores | Cablear el módulo, ejecutar en el PC y confirmar los resultados |
| 19–20-nov | Arquitectura | Explicó por qué debe haber un solo Border Router; investigó quién atiende emergencias en Manizales | Decidir la arquitectura y el lugar del centro |
| 20-nov | Bring-up de la HAT | Propuso y ejecutó el barrido de pines Pi ↔ SWD, identificó UART4 (GPIO12/13 ↔ PB01/PB00) y generó el firmware `centro_rcp_hat` | Conectar el SWD de la HAT, la antena y los radios |
| 20–21-nov | Software del centro | Diseñó y escribió el receptor UDP, la base de datos, el panel web y `wisun_nodos.py`; adaptó el centro al formato del punto | Pedir cambios (regla de duplicados), probar con el portal real |
| 20–21-nov | Wi-Fi propio | Configuró el AP `BOMBEROS-CENTRO` con un temporizador de seguridad | Elegir la clave; comprobar desde el celular |
| 21-nov | Pitch de la hackatón | Guion, diapositivas, presupuesto y referencias | Revisar y presentar |
| 24–25-nov | Organización e informe | Organizó los archivos, buscó proveedores, redactó el informe IEEE y correos | Revisar y enviar |
| 1-dic | Repositorio | Creó la estructura y los documentos de este proyecto a partir del historial | Revisar y completar |
| 4-dic | Arquitectura V2 | Actualizó los documentos al nuevo centro de mando (kit FG25-PK6011A + PC con Linux), a partir de la descripción de la arquitectura verificada por el equipo | Decidir el cambio (la Raspberry Pi 5 no era del equipo), montar el kit y verificar que la red funciona |
| 4-dic | Punto de acceso ↔ centro | Diagnosticó por qué el centro no confirmaba los reportes de la Pi (enviaba JSON), definió el formato y las respuestas del [Documento 3](03_Protocolo_Punto_Centro.md) y escribió las instrucciones para la sesión de la Pi. En la Pi adaptó `mesh.py` (formato, `OK`/`ERR`, registro de sockets, reintentos) y la autoprueba con simulador | Aprobar los cambios en la Pi, enviar reportes desde el celular y confirmar en el panel que llegaban |
| 5-dic | Repositorio: códigos y revisión | Revisó el repositorio; copió al repositorio el firmware, el software del centro, la configuración y los scripts, retirando archivos generados y rutas personales; escribió el README de `Codigo/` y corrigió inconsistencias de la documentación (por ejemplo, la ruta `/api/historial`, que el centro V2 no tiene); generó las partes de Fritzing | Pedir y revisar los cambios, decidir qué subir y aprobar la subida a `main` |
| 5-dic | Punto de acceso en campo (tareas 1 a 6) | Revisó el código de la Pi y señaló fallas (firewall después del AP, sin límite de reportes ni de intentos de inicio de sesión, sesiones sin vencimiento). Preparó y aplicó cada cambio con respaldo `.bak` y forma de revertirlo: firewall antes del AP, arranque automático, límite de 5 reportes por celular, límite de intentos y sesiones de 12 h, herramienta para cambiar contraseñas, contador de clientes del AP | Confirmar cada paso antes de aplicarlo, ejecutar los comandos con `sudo`, ejecutar el cambio de contraseñas, reiniciar la Pi y hacer las pruebas desde un iPhone |
| 5-dic | Código T7 «Seguridad / Policía» | Propuso el código T7 en el centro y en la Pi, creó la tabla única organismo → situación → código (`situaciones.py`) y el prefijo de la situación en el detalle; hizo la prueba manual por la consola del radio (CR-0021) | Decidir la tabla de códigos (Policía → T7, Inundación → T2), reiniciar el centro y enviar la prueba desde el iPhone (CR-0022) |
| 5-dic | Matriz de verificación y pruebas unitarias | Investigó cómo se hacen las matrices de verificación (manual de la NASA, guía de INCOSE, proyectos CubeSat). Escribió los requisitos medibles, la matriz y 113 pruebas unitarias automáticas (54 del centro y 59 del punto), que encontraron el defecto 32. Subió al repositorio el código de la Pi y la matriz | Pedir la matriz y el formato, revisar los resultados y aprobar la subida a `main` |
| 6-dic | Documentación | Revisó todos los documentos del repositorio y reportó la estructura del Documento 2 y las inconsistencias. Reestructuró el Documento 2, pasó los requisitos al Documento 1 y actualizó el README, el Documento 3 y esta declaración | Decidir qué corregir y en qué orden, y aprobar cada subida |

## 3. Cómo se verificó el resultado

| Elemento | Verificación realizada | Alcance |
|---|---|---|
| Firmware de los radios | `commander verify` tras cada grabación; `cpcd` y la consola del Socket respondiendo en el hardware real | Verificado en hardware |
| Identificación de pines de la HAT | La hipótesis inicial (sin conexión) era errónea; se repitió la prueba con un método controlado y se confirmó con el enlace funcionando | Verificado |
| Red Wi-SUN | Registros de `wsbrd`, ping y UDP en los dos sentidos | Verificado |
| Software del centro | `probar.py`, reportes reales enviados desde el portal del punto y 54 pruebas unitarias automáticas (53 OK; la restante es un fallo esperado que documenta el defecto 32, encontrado por las pruebas) | Verificado |
| Software del punto de acceso | Cada cambio se probó en la Pi con el iPhone (reinicio, firewall, límites, inicio de sesión, T7) y tiene su respaldo `.bak`. 59 pruebas unitarias automáticas en OK en el PC | Verificado en la Pi. *Pendiente: correr las pruebas unitarias en la Pi* |
| Matriz de verificación | Los estados salen de resultados con fecha (resúmenes de campo y pruebas automáticas). Un script comprueba que los requisitos y las pruebas coinciden entre los Documentos 1 y 2 y que los enlaces funcionan. Un conteo mal escrito (50 pruebas OK en vez de 49) se detectó al revisar y se corrigió | *Pendiente: revisión del equipo, responsables y subir las evidencias* |
| Documentación | *Pendiente: revisión por el equipo* | |

## 4. Contenido de los chats

Ver el [Documento 6](06_Registro_conversaciones.md). *Pendiente: incorporar las transcripciones.*

## 5. Responsabilidad

El equipo revisó, probó y aceptó todo el código y los documentos generados con ayuda de la IA, y responde por su contenido.
