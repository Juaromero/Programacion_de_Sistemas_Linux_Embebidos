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
| 7-dic-2026 | Reportes que no llegaban al centro: diagnóstico de una red Wi-SUN ajena y cambio a la red `WILINK` |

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

---

## Sesión del 7 de diciembre de 2026: reportes que no llegaban y cambio a la red WILINK

**Usuario (literal):**

> Revisa el cdentro de reportes, aprece que el mensaje a sido enviado y que se ha recibido pero no llega nada

**Respuesta del asistente (resumen):** comprobó que `centro.py`, `cpcd` y `wsbrd` funcionaban, pero que en `reportes.db` el último reporte era del 5-dic. El registro de `wsbrd` mostraba que el radio del punto (d0de) dejó de responder hacia las 11:27 y que ningún radio estaba unido. Propuso reiniciar d0de.

**Usuario (literal):**

> es que no se me conecta ningun radio, revisa

**Respuesta del asistente (resumen):** comparó el tráfico de radio con el del 5-dic: el centro transmitía, pero casi no recibía (6 tramas en una hora). Descartó la configuración del centro, que no había cambiado, y pidió revisar la antena y la placa de radio del kit. El usuario respondió que todo estaba bien. Para ver un radio por dentro se conectó d0df por consola a un adaptador USB-UART del PC. Primero hubo que cruzar TX y RX.

**Respuesta del asistente (resumen):** d0df estaba `Operational`, pero en **otra red**: su router de borde era `fd12:3456::da7a:3bff:fe3d:ca94` (no el centro) y su padre un radio ajeno (`…d05e`). Explicó que esa red usa el mismo nombre (`Wi-SUN Network`) y los mismos certificados de ejemplo, y propuso darle a la red un nombre propio.

**Usuario (literal):**

> Sí, cambiar a WILINK

**Acciones con herramientas (resumen):**

| Equipo | Acción |
|---|---|
| Centro | El usuario cambió `network_name` a `WILINK` en `/etc/wsbrd.conf` (con copia). wsbrd no arrancó (`Network Name out-of-date in storage`); el usuario apartó `/var/lib/wsbrd`, la creó vacía y arrancó el servicio. Listo a las 12:10:58 |
| d0df | El asistente guardó `WILINK` por consola. Error del asistente: usó `wisun reset` creyendo que reiniciaba el radio, pero borró sus ajustes; volvió a guardar el nombre (los demás ajustes ya eran los de fábrica) y usó `wisun disconnect` + `wisun join_fan11`. Junto al kit (−2 dBm) no terminó de unirse; el usuario lo alejó y se unió a las 12:42 |
| d0de | El usuario detuvo `gt-mesh`, ejecutó en la Pi el script que preparó el asistente (nombre, guardar y nueva unión) y volvió a arrancar `gt-mesh`. Unido a las 13:25, a 2 saltos por d0df |
| d117 | El asistente guardó `WILINK` por consola. Se autenticó y recibió dirección; tras un reinicio del router de borde (13:31:48) quedó unido a 1 salto |
| Documentación | `wsbrd.conf` y README de `Codigo/Configuracion/`, `INSTALACION.md`, README de `Codigo/` y del firmware `nodo_socket`, Documento 1 (parámetros y restricciones) y Documento 2 (resultados 4.7, defectos 38 y 39) |

**Usuario (literal):**

> listo dejame esto bien documentado , explicando que fue lo que se hizo

**Verificación humana realizada:** el usuario hizo los cambios con `sudo` en el centro y en la Pi y movió los radios. La lista de radios conectados (`wisun_nodos.py`) mostró d0df, d0de y d117 unidos a `WILINK`.

**Resultado aceptado o rechazado y por qué:** aceptado. La causa quedó comprobada en la consola de d0df, y los radios con el nombre nuevo se unieron al centro. Queda pendiente un reporte de prueba a 2 saltos.
