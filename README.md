# Programación de Sistemas Linux Embebidos

Repositorio de la materia **Programación de sistemas Linux embebido** (Ingeniería Electrónica, Universidad Nacional de Colombia, sede Manizales), donde se recopilan los proyectos desarrollados durante el semestre.

## Plataforma

| Componente | Detalle |
|---|---|
| SBC | **Raspberry Pi 4 Model B** (Raspberry Pi OS, Linux) |
| Microcontrolador | **ESP32-S3-DevKitC-1** con módulo **ESP32-S3-WROOM-1 N8R2** (Xtensa LX7, 8 MB flash, 2 MB PSRAM) |
| RTOS del microcontrolador | **Zephyr 4.5** |
| Toolchain | Zephyr SDK 1.0.1 (`xtensa-espressif_esp32s3_zephyr-elf`), CMake + Ninja, `west` |
| Servidor web | **Nginx** |

## Estructura del repositorio

```
Programacion_de_Sistemas_Linux_Embebidos/
├── Proyecto_1/    (pendiente)
├── Proyecto_2_Osciloscopio/   Osciloscopio de 2 canales: ESP32-S3 + SPI + Raspberry Pi + dashboard
└── Proyecto_3_WiLink/         Red urbana resiliente Wi-SUN: kit EFR32FG25 + PC (centro), Raspberry Pi 4 (punto), panel de Bomberos
```

Cada proyecto contiene:

```
<Proyecto>/
├── Codigo/        Código fuente (firmware, software del SBC, configuración)
├── Documentos/    Documentación, resultados de pruebas y declaración de uso de IA
├── Imagenes/      Diagramas, capturas y fotografías
└── README.md
```

## Proyectos

| Proyecto | Descripción | Estado |
|---|---|---|
| [Proyecto_1](Proyecto_1/) | Por definir | Pendiente |
| [Proyecto_2_Osciloscopio](Proyecto_2_Osciloscopio/) | **Sistema híbrido de adquisición analógica por SPI y dashboard embebido** (osciloscopio) | Terminado ([video](https://youtu.be/xypH554IGnA)) |
| [Proyecto_3_WiLink](Proyecto_3_WiLink/) | **WiLink: red urbana resiliente Wi-SUN para reportes de emergencia** (kit EFR32FG25 FG25-PK6011A + PC con Linux como Border Router, Raspberry Pi 4 + WS8858FLS como punto de acceso, panel web de Bomberos) | En desarrollo |
