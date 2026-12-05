# Partes de Fritzing — WiLink

| Archivo | Parte | Conectores |
|---|---|---|
| `FG25-PK6011A_kit_montado.fzpz` | **Kit completo, recomendado:** BRD4002A con la BRD4270B ya montada, en una sola parte | Los mismos de la placa base (J101, J102, EXP, P801, USB-C, Ethernet); P200/P201 van por dentro |
| `BRD4002A_ProKit_mainboard.fzpz` | BRD4002A Wireless Pro Kit Mainboard (placa base del FG25-PK6011A) | J101 y J102 (2x16, 2,54 mm), EXP P100 (2x10), Mini Simplicity P801, USB-C, Ethernet, P200/P201 para la radio board |
| `BRD4270B_FG25_radio_board.fzpz` | BRD4270B EFR32FG25 902-928 MHz +16 dBm (FG25-RB4270B) | P200/P201 (2x20, 1,27 mm) por debajo |
| `RaspberryPi_4_ModelB.fzpz` | Raspberry Pi 4 Model B | Header GPIO J8 (2x20, machos) con el pinout del datasheet; USB-C, 2x micro-HDMI, A/V, 2x USB 3.0, 2x USB 2.0 y Ethernet |
| `WS8858_WiSUN_DB_nodo.fzpz` | Silent Smart WS8858 Wi-SUN DB (EFR32FG25) | J1, J2 (14 pines c/u) y J3 trasero (2x10) |

**Importar:** en Fritzing, *Archivo → Abrir* (o arrastrar cada `.fzpz` a la ventana). Las partes quedan en el bin **Mis partes**.

**Kit montado:** para el diagrama del border router usa `FG25-PK6011A_kit_montado.fzpz`: ya trae la radio board encima y no hay que alinear nada. Vista previa: `preview_kit_montado.png`.

**Montar la radio board a mano (solo si usas las dos partes por separado, vista de protoboard):**

1. Deja la cuadrícula de protoboard en **0.1 in** (la de fábrica: *Ver → Establecer tamaño de cuadrícula…*) y activado *Ver → Alinear a la cuadrícula*. Fritzing ajusta cada parte a la cuadrícula usando su primer conector (Ethernet en la placa base, P200-1 en la radio board), y los dos están en múltiplos exactos de 0,1": así la radio cae justa o queda 2,54 mm corrida, nunca medio paso. **No uses 0.05 in**: con esa cuadrícula la radio puede quedar corrida 1,27 mm y los pines se conectan al vecino.
2. Coloca la BRD4002A y luego arrastra la BRD4270B encima, con sus cuadros de P200/P201 sobre los de la placa base (la antena SMA sobresale por arriba).
3. Al soltarla, los 80 pines deben pasar de **rojo a verde**. Ojo: si queda corrida, parte de los pines se ponen verdes pero conectados al pin equivocado y otros quedan rojos. Solo está bien montada con **todos** los pines en verde.

Si ya habías importado una versión anterior, bórrala del boceto y del bin *Mis partes* antes de importar estas (la placa base ahora es `_v5`, la radio board `_v2` y la Raspberry Pi `_v2`).

**Regenerar:** `python generar_partes.py` (también deja los SVG sueltos en `svg/`).

## De dónde sale cada dato

- **BRD4002A:** dibujado a escala 1:1 (125 × 60 mm) desde el plano de montaje *PCB4002A rev A04 – Top Assembly*: borde, J101/J102, P100, P200/P201, P801, USB, Ethernet, pila, botones, LCD, etc.
- **Nombres de J101/J102, EXP y P801:** manual *UG536 (BRD4270B) rev 1.0*, figuras 3.1 y 3.3 (pads de breakout), tabla 3.1 (EXP) y tabla 3.5 (Mini Simplicity). Cada pad lleva su serigrafía (F0…F20, P14…P45, VMCU, VRF, 5V, 3V3, GND), el pin del EFR32 y su función en el kit, p. ej. `J101-5 F0 PA2 SWDIO`. Los pines de alimentación iguales (GND, VMCU, VRF, 5V, 3V3) están unidos dentro de la parte.
- **Raspberry Pi 4 Model B:** datasheet *RP-008341-DS rel. 1.1*: medidas de la figura 1 (85 × 56 mm, agujeros a 3,5 mm, header centrado a 32,5 mm), pinout del J8 de la figura 3 y funciones de la tabla 5. Cada pin se llama como su GPIO BCM y su función principal (p. ej. `GPIO14 TXD0`); los pines 3V3, 5V y GND iguales están unidos dentro de la parte. La posición de los chips y puertos sale de la foto de la placa.
- **Nodo J1/J2:** serigrafía frontal. **J3:** serigrafía trasera, pasada a la vista frontal (columna junto al borde = GND, PB0/T0, PA5/CT, PB2/T1, —, PB4/K1, NRST, SWCLK, GND; columna interna = 3V6, PB1/R0, PA4/RT, PB3/R1, PD5/ACK, PD3/K2, PD2/AUX, SWDIO, IOVDD). Los pines repetidos (GND, 3V6, IOVDD, NRST, PB04) están unidos dentro de la parte.

## Pendiente de confirmar

- **Numeración de P200/P201:** el pin 1 sale de la marca del plano; se asume impares abajo y pares arriba. Como la radio board usa la misma numeración, las conexiones entre las dos partes son correctas igualmente.
- P200/P201 solo se conectan en la vista de protoboard (están ocultos en esquemático y PCB porque el manual no da la señal de cada pin).
- Los nombres de J101/J102 y del EXP valen para la BRD4270B: con otra radio board cambian (ver su manual).
