# Documento 5 — Declaración de uso de inteligencia artificial

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026

## 1. Modelo y herramienta

| Campo | Valor |
|---|---|
| Asistente | Claude (Anthropic). *Pendiente: confirmar los modelos usados en cada sesión* |
| Herramienta | **Claude Code**, con acceso a archivos, terminal, SSH a las Raspberry Pi y Simplicity Commander |
| Periodo | Del 19 de noviembre al 5 de diciembre de 2026 |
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
| 5-dic | Repositorio: códigos y revisión | Revisó el repositorio; copió al repositorio el firmware, el software del centro, la configuración y los scripts, retirando archivos generados y rutas personales; escribió el README de `Codigo/` y corrigió inconsistencias de la documentación (por ejemplo, la ruta `/api/historial`, que el centro V2 no tiene); generó las partes de Fritzing | Pedir y revisar los cambios, decidir qué subir y aprobar la subida a `main` |

## 3. Cómo se verificó el resultado

| Elemento | Verificación realizada | Alcance |
|---|---|---|
| Firmware de los radios | `commander verify` tras cada grabación; `cpcd` y la consola del Socket respondiendo en el hardware real | Verificado en hardware |
| Identificación de pines de la HAT | La hipótesis inicial (sin conexión) era errónea; se repitió la prueba con un método controlado y se confirmó con el enlace funcionando | Verificado |
| Red Wi-SUN | Registros de `wsbrd`, ping y UDP en los dos sentidos | Verificado |
| Software del centro | `probar.py` y reportes reales enviados desde el portal del punto | Verificado de forma manual. *Pendiente: pruebas automáticas* |
| Documentación | *Pendiente: revisión por el equipo* | |

## 4. Contenido de los chats

Ver el [Documento 6](06_Registro_conversaciones.md). *Pendiente: incorporar las transcripciones.*

## 5. Responsabilidad

El equipo revisó, probó y aceptó todo el código y los documentos generados con ayuda de la IA, y responde por su contenido.
