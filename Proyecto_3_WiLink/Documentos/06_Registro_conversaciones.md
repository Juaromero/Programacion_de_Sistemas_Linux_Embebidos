# Documento 6 — Registro de conversaciones con la IA

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026

## Convención

Herramienta: Claude Code. Los mensajes del usuario se transcriben **literalmente**; solo se retiran las credenciales (se indica `[omitido]`). Las respuestas del asistente se transcriben literalmente cuando se indica «literal»; en los demás casos se resumen fielmente. El trabajo con herramientas (lectura de archivos, comandos, grabación) se resume en tablas.

**Plantilla para cada sesión**

> **Sesión N — fecha — objetivo**
> **Usuario (literal):** …
> **Respuesta del asistente (literal o resumen):** …
> **Acciones con herramientas (resumen):** …
> **Verificación humana realizada:** …
> **Resultado aceptado o rechazado y por qué:** …

---

## Índice de sesiones

| Fecha | Objetivo |
|---|---|
| 19-nov-2026 | RCP con CPC, Border Router en el PC y primeros nodos |
| 19–20-nov-2026 | Revisión de la propuesta y arquitectura (un solo Border Router) |
| 20-nov-2026 | Intento con la Raspberry Pi 4 como Border Router (falla del CTS) |
| 20-nov-2026 | Raspberry Pi 5 + HAT: barrido de pines, firmware `centro_rcp_hat`, `wsbrd` listo |
| 20–21-nov-2026 | Software del centro (fases 1 a 3) y adaptación al formato del punto |
| 21-nov-2026 | Malla multisalto, explicaciones RCP vs Socket, Wi-SUN vs LoRa, pitch |
| 24-nov-2026 | Organización de archivos y búsqueda de proveedores |
| 25-nov-2026 | Informe IEEE para el Gateway IoT |
| 1-dic-2026 | Estructura de este repositorio |
| 4-dic-2026 | Plan de pruebas y cambio a la arquitectura V2 (kit FG25-PK6011A + PC) |
| 4-dic-2026 | Punto de acceso ↔ centro: contrato del Documento 3 y adaptación de `mesh.py` en la Pi |
| 5-dic-2026 | Partes de Fritzing, revisión del repositorio, subida de los códigos y README de `Codigo/` |
| 5-dic-2026 | Puesta a punto del punto de acceso para campo (tareas 1 a 6) y código T7 «Seguridad / Policía» |
| 5-dic-2026 | Matriz de verificación (investigación NASA/INCOSE), requisitos y pruebas unitarias automáticas |
| 6-dic-2026 | Revisión de los documentos, reestructuración del Documento 2 y corrección de inconsistencias |

> **Pendiente:** incorporar las transcripciones de cada sesión con la plantilla anterior.

---

## Sesión del 1 de diciembre de 2026: estructura del repositorio

**Usuario (literal):**

> La carpeta que estas es un git (https://github.com/Juaromero/Programacion_de_Sistemas_Linux_Embebidos), quiero que al igual que el proyecto 2 del osciloscopio, hagas el repositorio del proyecto 3 que es de WiLink, te voy a enviar el contexto del proyecto, dime que te envio para complementar este proyecto, ademas ten en cuenta el texto del profesor: [enunciado del Proyecto 3]

**Respuesta del asistente (resumen):** revisó la estructura del Proyecto 2 y la cruzó con el historial del proyecto y con el enunciado. Señaló los elementos mínimos que el historial no cubre (sensado o actuación, bring-up, factory reset, instrumentación soft, carcasa, lenguaje compilado, integrantes) y listó el material que debía enviarse (códigos, configuración, evidencias, imágenes, video y chats).

**Usuario (literal):**

> Quiero que con lo que tenemos hagas por el momento el git, con parecida la estructura de la carpeta de osciloscopio, mas tarde te subo los codigos

**Acciones con herramientas (resumen):** renombró `Proyecto_3` a `Proyecto_3_WiLink`; creó el README, `INSTALACION.md`, los documentos 1 a 6 y las carpetas `Codigo/`, `Imagenes/` y `Video/` con su README; actualizó el README raíz y el `.gitignore`. Marcó como *pendiente* todo lo que el historial no confirma.

**Verificación humana realizada:** *pendiente.*
