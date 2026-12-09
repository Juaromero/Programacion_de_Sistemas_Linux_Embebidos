# Documento 4 — Declaración de participación y aportes

**WiLink: red urbana resiliente Wi-SUN para reportes de emergencia**
Universidad Nacional de Colombia — Sede Manizales · Programación de sistemas Linux embebido · Diciembre de 2026

Los integrantes declaran la participación y los aportes siguientes en el desarrollo del proyecto WiLink. El equipo está formado por **tres personas**.

## Integrantes, roles y actividades

| # | Integrante | Rol técnico | Actividades principales |
|---|---|---|---|
| 1 | Juan David Romero Calderón | Arquitectura de red y software del centro de mando | Definió la arquitectura de un solo Border Router; configuró el RCP, CPC, `cpcd` y `wsbrd`; desarrolló el receptor UDP, el almacén y el panel web del centro; creó la estructura del repositorio y los documentos técnicos. |
| 2 | Sebastián Tovar Jiménez | Diseño de red, puesta en marcha y documentación de hardware | Estudió la ubicación de los nodos y el presupuesto de energía; puso en marcha el punto de acceso Raspberry Pi 4 + WS8858; escribió los manuales de montaje, flasheo y operación, y la especificación de la interfaz del portal. |
| 3 | Juan Pablo Vargas Córdoba | Verificación, pruebas de campo y gestión del repositorio | Construyó la matriz de verificación y el plan de pruebas; ejecutó la campaña de campo del 8 de diciembre; consolidó las evidencias, actualizó el firmware y mantuvo la consistencia del repositorio. |

## Aportes detallados

Aportes de cada integrante:

### Juan David Romero Calderón

- **Arquitectura:** definió la red Wi-SUN FAN 1.1 con un único Border Router y dirigió el cambio de la arquitectura V1 (Raspberry Pi 5 + HAT) a la V2 (kit FG25-PK6011A + PC), recogido en el Documento 1.
- **Border Router:** configuró el firmware RCP, el enlace CPC (`cpcd`) y `wsbrd`; fijó la red `WILINK` y el prefijo IPv6 `fd12:3456::/64`.
- **Centro de mando:** desarrolló el receptor UDP del puerto 1234, el intérprete de los formatos del punto, el almacén SQLite con radicados y detección de duplicados, los avisos de turnos faltantes y el panel web con actualización en vivo.
- **Repositorio y documentación:** creó la estructura del repositorio, los Documentos 1 a 6, las partes de Fritzing y el informe de la prueba GT01 «LaNubia» con el centro V2.

### Sebastián Tovar Jiménez

- **Diseño de red:** seleccionó sitios sobre postes reales de CHEC, estimó alcance y consumo por nodo y documentó la restricción de un solo Border Router.
- **Punto de acceso:** montó y puso en marcha la Raspberry Pi 4 con el radio WS8858 (firmware SoC Socket), verificó la consola UART y el enlace con la malla, y documentó el entorno de operación del punto.
- **Documentación de hardware y operación:** escribió la guía de flasheo de los Silent Smart, el manual del punto de acceso, el resumen de comandos Wi-SUN y la especificación de la interfaz del portal del punto de encuentro.
- **Entorno de firmware:** preparó los proyectos Wi-SUN en Simplicity Studio y las imágenes de firmware usadas en los radios.

### Juan Pablo Vargas Córdoba

- **Verificación:** construyó la matriz de verificación y el plan de pruebas del Documento 2, con 43 requisitos y sus criterios medibles, y la guía de ejecución de pruebas.
- **Campaña de campo:** ejecutó las verificaciones del 8 de diciembre (30 de 43 requisitos), incluidos la unión de los nodos, la recuperación con el vigilante del punto, la confirmación de reportes y la ráfaga de 20.
- **Evidencias:** consolidó los registros y capturas en `Documentos/Resultados_Pruebas/`, y documentó las fallas y su estado.
- **Repositorio e integración:** subió y organizó el código del centro, el punto de acceso, el firmware, la configuración y los scripts; actualizó el firmware `nodo_socket` del 8 de diciembre y revisó la consistencia de la documentación.

## Apoyo de herramientas de inteligencia artificial

El uso de la IA se declara en el [Documento 5](05_Declaracion_uso_IA.md), y el contenido de los chats está en el [Documento 6](06_Registro_conversaciones.md).
