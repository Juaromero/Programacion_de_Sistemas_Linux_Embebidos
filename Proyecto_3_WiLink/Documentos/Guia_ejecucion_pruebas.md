# Guía de ejecución de las pruebas — WiLink

Esta guía explica, para cada prueba de la [matriz de verificación](02_Matriz_verificacion_y_plan_de_pruebas.md), **qué hay que hacer, qué se debe guardar y cuándo se aprueba**. Se sigue con el montaje armado de la **arquitectura V2**: kit FG25-PK6011A (Border Router RCP, ID …2361) conectado a un **PC con Linux** (centro), Raspberry Pi 4 + WS8858FLS d0de (punto) y WS8858FLS d0df (repetidor).

Salvo que se diga otra cosa, los comandos se ejecutan **en el PC del centro**.

**Contenido:** [0. Antes de empezar](#0-antes-de-empezar) · [1. Radios](#1-radios-ut-rf) · [2. Enlace host ↔ radio](#2-enlace-host--radio-ut-sbc) · [3. Red Wi-SUN](#3-red-wi-sun-it-01-a-it-05) · [4. Software del centro](#4-software-del-centro-ut-sw) · [5. Extremo a extremo y panel](#5-extremo-a-extremo-y-panel-it-06-a-it-09) · [6. Producto](#6-producto-bring-up-factory-reset-sensado-arranque) · [7. Instrumentación soft](#7-instrumentación-soft-is) · [8. Robustez](#8-robustez-rb) · [9. Mediciones](#9-mediciones-me) · [9b. Carcasa](#9b-carcasa-ca) · [10. Entrega de la evidencia](#10-entrega-de-la-evidencia)

---

## 0. Antes de empezar

### 0.1 Qué se guarda en cada prueba

| Tipo | Formato | Ejemplo | ¿Va a Git? |
|---|---|---|---|
| **Salida de consola** | `.log` (texto) | `UT-SBC-04_wsbrd_ready.log` | Sí, en `Resultados_Pruebas/` |
| **Captura de pantalla** | `.png` | `IT-06_panel_radicado.png` | Sí, en `Resultados_Pruebas/` |
| **Foto del montaje** | `.jpg` (redimensionada a ~1600 px) | `ME-01_repetidor_50m.jpg` | Sí, en `Imagenes/` |
| **Tabla de mediciones** | `.csv` | `ME-01_rssi_distancia.csv` | Sí, en `Resultados_Pruebas/` |
| **Clip de video** | `.mp4` | `FR-01_factory_reset.mp4` | **No** (se usa para el video final) |
| **Hoja de registro** | Fila en la sección 5 del Documento 2 | — | Sí |

**Nombre de los archivos:** `<ID>_<descripcion_corta>.<ext>`, sin espacios ni tildes.

### 0.2 Hoja de registro de cada prueba

Anoten esto para cada ejecución. Después se pasa al [Documento 2, sección 5](02_Matriz_verificacion_y_plan_de_pruebas.md#5-registro-de-resultados).

```
ID:            IT-05
Fecha y hora:  2026-12-05 15:40
Implementó:    (quien hizo la función)
Probó:         (quien ejecuta la prueba; distinto de quien implementó)
Equipos:       PC + kit 2361 · punto d0de (Pi 4) · repetidor d0df
Firmware:      wisun_rcp_centro.s37 (SHA256 …) · nodo_soc_socket_uart.s37 (SHA256 …)
Resultado:     Aprobada / Fallida / Parcial
Valores:       (latencia, tiempos, RSSI…)
Observaciones: (lo raro, lo que falló, lo que se repitió)
Evidencia:     IT-05_multisalto_antes.log, IT-05_multisalto_despues.log
```

### 0.3 Preparación (una sola vez)

1. Instalar las herramientas de inspección en el PC del centro (y `picocom` también en la Raspberry Pi 4):
   ```bash
   sudo apt install strace valgrind picocom netcat-openbsd lsof
   ```
2. Crear la carpeta de evidencias en el PC del centro (y en la Pi 4 para los logs del punto):
   ```bash
   mkdir -p ~/evidencias
   ```
3. Al **comienzo** de cada log, escribir la fecha con `date`. Así cada archivo dice cuándo se tomó:
   ```bash
   { date; comando; } 2>&1 | tee ~/evidencias/<ID>_<nombre>.log
   ```
4. Tener un **cronómetro** (el del celular) para las pruebas de tiempo.
5. Si van a grabar el video final, graben clips de las pruebas marcadas con 🎥.
6. **Poner en hora la Raspberry Pi 4**, que no tiene RTC ni acceso a NTP y el 4-dic iba ~85 min atrasada. Sin esto, las horas de la Pi y del centro no se pueden comparar:
   ```bash
   sudo date -s "AAAA-MM-DD HH:MM:SS"    # con la hora del PC del centro; se pierde al apagar
   ```
   Mientras tanto, para medir tiempos de extremo a extremo usen el **cronómetro** o solo la hora del centro.

> ⚠️ **En la consola del radio nunca usar `wisun reset`: borra la configuración.** Para reconectar el radio se usa `wisun disconnect` y luego `wisun join_fan11`.

---

## 1. Radios (UT-RF)

### UT-RF-01 / UT-RF-02 — Grabar y verificar el firmware

**Objetivo:** comprobar que cada radio tiene el firmware correcto y que la grabación quedó íntegra.

**Pasos (en el PC, con Simplicity Commander):**
1. Detener `wsbrd` y `cpcd` (la red se cae) y cerrar cualquier `commander rtt connect` abierto.
2. **UT-RF-01, radio del kit** (con la BRD4270B puesta). Leer el ID (debe terminar en **2361**), grabar y verificar:
   ```bash
   commander device info --serialno <serie-del-kit> | tee ~/evidencias/UT-RF-01_kit_2361.log
   commander flash  wisun_rcp_centro.s37 --serialno <serie-del-kit> | tee -a ~/evidencias/UT-RF-01_kit_2361.log
   commander verify wisun_rcp_centro.s37 --serialno <serie-del-kit> | tee -a ~/evidencias/UT-RF-01_kit_2361.log
   ```
   Si se reprogramó el radio del kit, hay que repetir la vinculación (UT-SBC-03).
3. **UT-RF-02, módulos WS8858FLS.** Desconectar el USB, **retirar la BRD4270B** y cablear el módulo (VDD → VRF, GND, DIO → F0, CLK → F1, NRST → F4). Conectar el USB y comprobar que el ID **no** termina en 2361:
   ```bash
   commander device info --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56 | tee ~/evidencias/UT-RF-02_d0de.log
   commander flash  nodo_soc_socket_uart.s37 --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56 | tee -a ~/evidencias/UT-RF-02_d0de.log
   commander verify nodo_soc_socket_uart.s37 --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56 | tee -a ~/evidencias/UT-RF-02_d0de.log
   ```
   Repetir con cada módulo: un log por radio (`UT-RF-02_d0de.log`, `UT-RF-02_d0df.log`).
4. Volver a poner la BRD4270B y arrancar `cpcd` → `wsbrd`.
5. Comprobar el hash de las imágenes: `sha256sum *.s37 | tee ~/evidencias/UT-RF-00_sha256.log`.

**Guardar:** un log por radio con el *Unique ID*, el resultado de `flash` y el de `verify`, y `UT-RF-00_sha256.log`.
**Aprobada si:** el ID es el esperado y `verify` termina sin errores.

### UT-RF-03 — Consola del SoC Socket

**Objetivo:** comprobar que el nodo arranca y se une a la red.

**Pasos:**
1. Con el centro listo, abrir la consola del radio del punto **en la Raspberry Pi 4**. Primero hay que detener `gt-mesh`, porque ocupa la UART:
   ```bash
   sudo systemctl stop gt-mesh
   picocom -b 115200 /dev/ttyAMA3 --logfile ~/evidencias/UT-RF-03_consola_d0de.log
   ```
   Al terminar, salir de `picocom` y volver a arrancarlo: `sudo systemctl start gt-mesh`.
   (Para el repetidor, usar un adaptador USB-UART de 3,3 V en PA08/PA09.)
2. Escribir `wisun get wisun` cada minuto hasta ver `join_state = Operational (5)`.
3. Salir con `Ctrl+A` `Ctrl+X`.

**Guardar:** el log de la consola y el tiempo que tardó en llegar a `Operational`.
**Aprobada si:** llega a `Operational (5)`.

---

## 2. Enlace host ↔ radio (UT-SBC)

Es el requisito **"Comunicación SBC – microcontrolador"** del enunciado. Conviene documentarlo bien en los dos extremos: el PC con el kit (centro) y la Raspberry Pi 4 con su módulo (punto).

### UT-SBC-01 — El PC reconoce el kit

**Objetivo:** mostrar que el kit aparece por una ruta fija y que el USB está estable.

**Pasos:**
```bash
{ date; ls -l /dev/serial/by-id/; ls -l /dev/ttyACM*; journalctl -k --since "1 hour ago" | grep -i "usb disconnect"; } | tee ~/evidencias/UT-SBC-01_kit_usb.log
```

**Guardar:** el log y una **foto** del kit (BRD4002A + BRD4270B con antena) conectado al PC.
**Aprobada si:** aparece la ruta `usb-Silicon_Labs_J-Link_Pro_OB_…-if00` y no hay desconexiones recientes.

### UT-SBC-02 — cpcd conecta con el radio

**Pasos (terminal 1 del PC):**
```bash
sudo cpcd --conf /usr/local/etc/cpcd.conf 2>&1 | tee ~/evidencias/UT-SBC-02_cpcd.log
```
Esperar a que muestre la versión del secundario y dejarlo corriendo para las pruebas siguientes.

**Guardar:** el log, en el que deben verse la versión del secundario (CPC y APP), la velocidad (921600), el control de flujo y que el enlace está cifrado.
**Aprobada si:** arranca sin `secondary seems unresponsive` ni errores de E/S.

### UT-SBC-03 — Vinculación cifrada (ECDH)

**Cuándo:** en un equipo nuevo, después de reprogramar el radio del kit o después de un factory reset (forma parte de BU-01 y FR-02).
```bash
sudo mkdir -p /root/.cpcd
sudo cpcd --conf /usr/local/etc/cpcd.conf --bind ecdh 2>&1 | tee ~/evidencias/UT-SBC-03_bind.log
```
**Guardar:** el log con `Binding successful`. **No** guardar ni copiar `binding.key`.

### UT-SBC-04 — Border Router listo

**Pasos (terminal 2 del PC):**
```bash
sudo wsbrd -F /etc/wsbrd.conf 2>&1 | tee ~/evidencias/UT-SBC-04_wsbrd.log
```
Dejarlo corriendo. Este log sirve también como evidencia de IT-01, IT-05 y ME-01. En otra terminal:
```bash
ip -br addr show tun0 | tee ~/evidencias/UT-SBC-04_tun0.log
```

**Guardar:** el log completo de la sesión (se cierra al terminar las pruebas) y `UT-SBC-04_tun0.log`.
**Aprobada si:** aparece `Wi-SUN Border Router is ready` y `tun0` tiene `fd12:3456::b635:22ff:fe98:2361/64`.

### UT-SBC-05 — La Raspberry Pi 4 habla con su radio

**Pasos (en la Raspberry Pi 4):**
```bash
{ date; grep -n uart /boot/firmware/config.txt; ls -l /dev/ttyAMA3; } | tee ~/evidencias/UT-SBC-05_uart3.log
```
Después, con `gt-mesh` corriendo, ver en su registro cómo abre el socket y le dicta un reporte al radio:
```bash
journalctl -u gt-mesh --since "10 min ago" --no-pager | tee -a ~/evidencias/UT-SBC-05_uart3.log
```

**Guardar:** el log y una **foto** del cableado Pi 4 ↔ módulo.
**Aprobada si:** existe `/dev/ttyAMA3` y en el registro aparecen `[Socket created: N]`, el `socket_write` y la respuesta del radio. *Aprobada el 4-dic.*

### UT-PT-01 — Autoprueba del programa del punto

**Objetivo:** probar `mesh.py` sin radio ni centro reales: la autoprueba usa su propia base, un backend en el puerto 18000, un registro en `/tmp` y un simulador (`mesh_sim.py`) que imita el firmware y el centro V2.

**Pasos (en la Raspberry Pi 4):**
```bash
sudo /opt/gt/tools/mesh-selftest.sh 2>&1 | tee ~/evidencias/UT-PT-01_selftest.log
```

**Guardar:** el log.
**Aprobada si:** todas las comprobaciones salen OK. *El 4-dic dio 26/26.*

### UT-PT-02 — El punto respeta un `ERR` del centro

**Pasos:** enviar desde el portal un reporte que el centro rechace (por ejemplo, un campo inválido; definir cuál con el código de `formato.py`). Revisar el estado del reporte en el panel de la Pi y en el registro de `gt-mesh`.
**Guardar:** el registro de `gt-mesh`, la línea del centro con el `ERR` y una captura del panel de la Pi.
**Aprobada si:** el reporte queda `rechazado`, con el motivo, y la Pi no lo reintenta.

---

## 3. Red Wi-SUN (IT-01 a IT-05)

### IT-01 — Unión de un nodo 🎥

**Objetivo:** ver el proceso completo de autenticación y medir cuánto tarda.

**Pasos:**
1. Con `wsbrd` listo y el nodo apagado, poner el cronómetro en cero.
2. Encender el nodo y arrancar el cronómetro.
3. Seguir en el log de wsbrd las etapas: **EAPOL** (autenticación), **DHCP** (dirección IPv6) y **DAO** (ruta RPL).
4. Detener el cronómetro cuando aparezca en:
   ```bash
   sudo python3 wisun_nodos.py | tee ~/evidencias/IT-01_nodos.log
   ```
5. Repetirlo **3 veces** con el mismo nodo (apagar, esperar 1 minuto y encender).

**Guardar:** `IT-01_nodos.log`, el fragmento del log de wsbrd con las tres etapas y los 3 tiempos (van a ME-03).
**Aprobada si:** el nodo se une en menos de 5 minutos.

### IT-02 — Ping del centro a cada radio

```bash
ping -c 100 fd12:3456::4e97:a1ff:fe68:d0df | tee ~/evidencias/IT-02_ping_d0df.log
ping -c 100 fd12:3456::4e97:a1ff:fe68:d0de | tee ~/evidencias/IT-02_ping_d0de.log
```
**Guardar:** los logs; la última línea trae el % de pérdida y la latencia mínima, promedio y máxima.
**Aprobada si:** la pérdida es menor del 5 %. Anoten los valores, porque se usan en ME-02. Referencia del 4-dic: d0df respondió en 323–365 ms con 0 % de pérdida; el punto d0de, a −91/−96 dBm, en ~2,3 s (entre 0,1 y 5,7 s). Con latencias así, usen `ping -W 10` para que no cuente como perdido un paquete que solo llegó tarde.

### IT-03 — UDP centro → nodo (eco)

**Pasos:**
1. En el PC del centro:
   ```bash
   echo "Hola_desde_el_centro" | nc -6 -u -w 3 fd12:3456::4e97:a1ff:fe68:d0df 1234 | tee ~/evidencias/IT-03_eco.log
   ```
2. Debe volver el mismo texto.

**Guardar:** el log.
**Aprobada si:** el eco vuelve idéntico.

### IT-04 — UDP nodo → centro (reporte con radicado)

**Pasos:**
1. Terminal 3 del PC: `cd ~/centro && sudo python3 centro.py 2>&1 | tee ~/evidencias/IT-04_centro.log`.
2. En la consola del radio del punto (`picocom` en la Pi 4, con `gt-mesh` detenido, como en UT-RF-03):
   ```
   wisun udp_client
   wisun socket_write <id> fd12:3456::b635:22ff:fe98:2361 1234 LANUBIA|900|T1|C0|Prueba|Sin_nombre||Prueba_IT04
   wisun socket_read <id>
   ```
   Usar un turno alto (900 o más) para no chocar con los turnos reales del punto. Si `socket_read` no trae nada, repetirlo durante 40 s: con el enlace débil la respuesta puede tardar.
3. Debe volver `OK|LANUBIA|900|CR-NNNN`.

*El 4-dic la prueba manual dio `OK|LANUBIA|900|CR-0011`, y los 7 reportes de `gt-mesh` recibieron radicado.*

**Guardar:** el log de la consola del nodo y `IT-04_centro.log`.
**Aprobada si:** el centro asigna un radicado y el nodo recibe el `OK`.

### IT-05 — Malla multisalto y recuperación 🎥

**Objetivo:** demostrar que el punto llega al centro a través del repetidor y que la red se reorganiza sola.

**Lo que pasó el 4-dic:** con d0df más cerca del punto (−67/−73 dBm desde el centro) y el radio del punto reconectado, el punto **siguió escogiendo al centro como padre**: para RPL el enlace directo, aunque débil (−93 dBm), sale más barato que dos saltos. Mover solo el repetidor no basta.

**Pasos:**
1. Obligar al punto a ir por d0df. En orden de preferencia:
   - Ubicar el punto (d0de) donde **no** alcance al centro, pero sí a d0df (más lejos, detrás de paredes).
   - O, en la consola del radio del punto (`gt-mesh` detenido): `wisun mac_deny <MAC-del-centro>`, **sin `wisun save`**, y luego `wisun disconnect` + `wisun join_fan11`. El punto queda sin red unos 2 minutos mientras se une otra vez.
   - El firmware del radio no muestra vecinos: para saber qué padre tomó, mirar `ip_address_primary_parent` en `wisun get wisun` o la ruta en `wisun_nodos.py`.
2. Esperar a que se una y registrar la ruta:
   ```bash
   sudo python3 wisun_nodos.py | tee ~/evidencias/IT-05_antes.log
   ping -c 20 fd12:3456::4e97:a1ff:fe68:d0de | tee -a ~/evidencias/IT-05_antes.log
   ```
   Debe decir "vía d0df, 2 saltos".
3. **Mover el punto al alcance del centro** (o quitar el `mac_deny` con `wisun mac_allow` y reconectar) y **apagar el repetidor**. Arrancar el cronómetro.
4. Repetir el ping cada 30 s hasta que vuelva a responder. Detener el cronómetro.
5. Registrar la nueva ruta: `sudo python3 wisun_nodos.py | tee ~/evidencias/IT-05_despues.log`.

**Guardar:** los dos logs, el tiempo de recuperación y una **foto** de la ubicación de los equipos.
**Aprobada si:** primero hay 2 saltos y, después de apagar el repetidor, el punto vuelve a responder directo al centro.

### IT-11 — Desconexión del USB del kit

**Objetivo:** comprobar qué pasa si el kit se desconecta (el defecto que más problemas dio en V2) y que la red vuelve.

**Pasos:**
1. Con la red funcionando, desconectar el USB del kit 10 s y volver a conectarlo.
2. Guardar lo que pasó: `journalctl -k --since "5 min ago" | tee ~/evidencias/IT-11_usb.log`.
3. Arrancar de nuevo `cpcd` y `wsbrd` (o comprobar que `systemd` lo hace solo, cuando exista IT-10) y cronometrar hasta que los nodos vuelvan a aparecer en `wisun_nodos.py`.

**Guardar:** el log, los registros de cpcd y wsbrd y el tiempo hasta que los nodos vuelven.
**Aprobada si:** los nodos vuelven a unirse sin tocar los radios.

### IT-12 — Reintentos con un enlace débil

**Objetivo:** demostrar que ningún reporte se pierde ni se duplica aunque se pierdan datagramas.

**Pasos:**
1. Con el punto en su enlace normal (o más lejos, para empeorarlo), enviar 5 o más reportes desde el portal.
2. Esperar a que todos queden `synced` en la Pi (puede tardar varios minutos: espera de 40 s y reintentos a 1, 2, 4, 8 y 10 min).
3. Contrastar, reporte por reporte, los **intentos** de la Pi (registro de `gt-mesh` o su base) con las **recepciones** del centro (columna `recepciones` de su base, o `ver.py`).

**Guardar:** el registro de `gt-mesh`, la salida de `ver.py` y una tabla `IT-12_reintentos.csv` con `reporte, radicado, intentos_pi, recepciones_centro`, como la de la sección 5.4 del Documento 2.
**Aprobada si:** todos los reportes tienen radicado y ninguno aparece dos veces en el centro. *Aprobada el 4-dic: 7/7, con 7 de 14 envíos reintentados y NUBIA-000005 recibido 2 veces con el mismo CR-0004.*

### IT-13 — Arranque autónomo del punto

**Pasos:** apagar y encender la Raspberry Pi 4. Cronometrar hasta que el portal responda desde un celular.
```bash
{ date; systemctl status gt-backend gt-mesh --no-pager; journalctl -b -u gt-backend -u gt-mesh --no-pager | head -100; } | tee ~/evidencias/IT-13_arranque_punto.log
```
**Guardar:** el log y el tiempo de arranque.
**Aprobada si:** los dos servicios arrancan solos y el siguiente reporte llega al centro.

---

## 4. Software del centro (UT-SW)

No necesitan radios: `centro.py` y `probar.py` corren en el mismo PC.

### UT-SW-01 a UT-SW-04 — Formatos, duplicados, turnos y prioridades

**Pasos:**
1. **Con una base de datos de prueba** (para no ensuciar la real): mover `reportes.db` a un respaldo, o correr el centro en una copia de la carpeta.
2. Terminal A: `sudo python3 centro.py`.
3. Terminal B:
   ```bash
   python3 probar.py 2>&1 | tee ~/evidencias/UT-SW-01_probar.log
   python3 ver.py    2>&1 | tee ~/evidencias/UT-SW-01_ver.log
   ```
4. Revisar en la salida, mensaje por mensaje:
   - **UT-SW-01:** el formato completo y el corto reciben `OK`; el texto libre no recibe respuesta y queda en "mensajes libres".
   - **UT-SW-02:** el reenvío idéntico devuelve **el mismo** radicado; el mismo turno con otro contenido crea un radicado nuevo con el aviso "turno repetido".
   - **UT-SW-03:** al saltar un turno aparece "falta el N".
   - **UT-SW-04:** un reporte con C3 o C4 sube un nivel de prioridad.

**Guardar:** los dos logs y una captura del panel con los reportes de prueba.
**Aprobada si:** las 11 respuestas coinciden con lo esperado. Si alguna no coincide, anotar cuál.

### UT-SW-05 — El panel no ejecuta código recibido

**Pasos:** enviar un reporte cuyo detalle sea `<script>alert(1)</script>` (con `probar.py` o con `nc -u`).
**Guardar:** captura del panel donde se vea el texto tal cual.
**Aprobada si:** no aparece ninguna ventana emergente y se ve el texto literal.

### UT-SW-06 — Un solo receptor

**Pasos:** con `centro.py` corriendo, lanzar otro en una segunda terminal.
**Guardar:** el log del segundo, con el mensaje de puerto ocupado.
**Aprobada si:** el segundo termina con un mensaje claro y el primero sigue funcionando.

### UT-SW-07 — Pruebas unitarias automáticas

**Pendiente:** hay que escribir los tests (`tests/test_formato.py`, `tests/test_almacen.py`) cuando el código esté en el repositorio.
```bash
python3 -m unittest discover -s tests -v 2>&1 | tee UT-SW-07_unittest.log
```
**Aprobada si:** todos los tests terminan en `OK`.

---

## 5. Extremo a extremo y panel (IT-06 a IT-09)

### IT-06 — Portal del punto → centro → confirmación 🎥

Es la prueba más importante del video.

**Pasos:**
1. Red completa encendida (centro, repetidor y punto) y `centro.py` corriendo con log.
2. Un celular se conecta al Wi-Fi `RED-EMERGENCIA-GT01` (abierto) y llena un reporte en el portal.
3. El PC del centro (u otro equipo de su red local) tiene abierto `http://<ip-del-PC>:8080` con el sonido activado.
4. Cronometrar desde que se pulsa "Enviar" hasta que el reporte aparece en el panel del centro, y desde ese momento hasta que en la Pi queda `synced` y el portal deja de mostrar "Enviado… esperando confirmación".

**Guardar:** capturas del portal (esperando y confirmado), captura del panel con el radicado, el log de `centro.py`, el registro de `gt-mesh` y los dos tiempos.
**Aprobada si:** el reporte llega con radicado y queda confirmado en la Pi. *Aprobada el 4-dic: NUBIA-000007 → CR-0007, confirmado en ~72 s.*

### IT-07 — Estados de atención

**Pasos:** en el panel, llevar el reporte de IT-06 por *Verificar → Despachar → En sitio → Atendido*; descartar otro reporte.
```bash
curl -s http://localhost:8080/api/historial | tee ~/evidencias/IT-07_historial.json
```
**Guardar:** capturas de cada estado y el JSON del historial.
**Aprobada si:** cada cambio queda en el historial con la hora.

### IT-08 — Estado de la red en el panel

**Pasos:** abrir la pestaña "Estado de la red", apagar un nodo y esperar unos 2 minutos (el ping es cada 60 s).
**Guardar:** capturas antes y después.
**Aprobada si:** el nodo apagado desaparece de la lista de radios en línea.

### IT-09 — Panel desde otro equipo sin internet

**Pasos:** desconectar el PC del centro de internet. Desde un celular o portátil conectado a la misma red local que el PC (sin datos móviles), abrir `http://<ip-del-PC>:8080`. La IP del PC se ve con `ip -br addr`.
**Guardar:** captura del celular y la lista de equipos que lo usan:
```bash
{ ip -br addr; ip neigh; sudo ss -tnp | grep 8080; } | tee ~/evidencias/IT-09_clientes.log
```
**Aprobada si:** el panel se usa desde el otro equipo sin internet.

---

## 6. Producto: bring-up, factory reset, sensado, arranque

> Primero hay que **implementar** estas funciones. Los pasos se ajustan cuando estén definidas.

### IT-10 — Arranque autónomo con `systemd` 🎥

**Pasos:**
1. Reiniciar el PC del centro con el kit conectado. Cronometrar hasta que el panel responda.
2. Revisar los servicios:
   ```bash
   { date; systemctl status cpcd wsbrd centro --no-pager; journalctl -b -u cpcd -u wsbrd -u centro --no-pager | head -200; } | tee ~/evidencias/IT-10_arranque.log
   ```
3. Matar un servicio y ver que vuelve: `sudo kill -9 $(pidof wsbrd)`, esperar 10 s y repetir `systemctl status wsbrd`.

**Guardar:** el log y el tiempo de arranque.
**Aprobada si:** todo sube solo, en orden (cpcd → wsbrd → centro), y el servicio que se mató se reinicia.

### BU-01 — Bring-up siguiendo el manual 🎥

**Objetivo:** demostrar que una persona no experta configura el equipo con el manual.

**Pasos:**
1. Partir de un equipo en estado de fábrica (después de FR-01).
2. **Un integrante que no implementó el bring-up** sigue `INSTALACION.md` (sección 5) **sin ayuda**. Otro integrante solo observa y anota.
3. Anotar cada paso: tiempo, dudas y errores del manual.

**Guardar:** la hoja de observación (pasos, tiempo total, dudas), los logs que produzca (por ejemplo UT-SBC-03) y capturas del resultado (panel funcionando).
**Aprobada si:** el equipo queda funcionando sin ayuda. Las dudas se usan para corregir el manual.

### FR-01 — Factory reset 🎥

**Pasos:**
1. **Antes:** guardar el estado (hay datos, vinculación y estado de la red):
   ```bash
   { date; ls -l ~/centro/reportes.db; sudo ls -l /root/.cpcd/ /var/lib/wsbrd/; } | tee ~/evidencias/FR-01_antes.log
   ```
2. Ejecutar el factory reset (botón o comando, según se implemente).
3. **Después:** repetir el mismo comando y guardarlo en `FR-01_despues.log`.

**Guardar:** los dos logs y el clip del procedimiento (por ejemplo, mantener presionado el botón).
**Aprobada si:** todo lo configurado en el bring-up quedó borrado y el equipo pide el bring-up de nuevo.

### FR-02 — Bring-up después del reset

Repetir BU-01 justo después de FR-01. **Guardar** lo mismo que en BU-01.

### FR-03 — Protección contra un reset accidental

**Pasos:** pulsar el botón brevemente (o ejecutar el comando sin confirmar).
**Aprobada si:** no se borra nada. **Guardar:** el log de `FR-01_antes.log` repetido.

### SE-01 — Sensado o actuación

**Pasos (genéricos, se ajustan a la variable elegida):**
1. Medir la variable con el sistema y, al mismo tiempo, con un instrumento de referencia (multímetro, termómetro, luxómetro del celular…) en al menos 5 puntos del rango.
2. Si es un actuador: provocar el evento (por ejemplo, un reporte crítico) y comprobar que actúa.

**Guardar:** `SE-01_mediciones.csv` (valor del sistema, valor de referencia, error), una foto del montaje y un clip si es un actuador.
**Aprobada si:** el error está dentro de la tolerancia que se defina, o el actuador responde siempre.

---

## 7. Instrumentación soft (IS)

### IS-01 — Memoria y CPU

**Pasos:**
1. En reposo, durante 1 minuto:
   ```bash
   top -b -d 1 -n 60 -p $(pidof cpcd),$(pidof wsbrd),$(pgrep -f centro.py) > ~/evidencias/IS-01_top_reposo.log
   ```
2. Repetir mientras `probar.py` envía reportes en bucle (`IS-01_top_carga.log`).
3. Memoria residente:
   ```bash
   for p in cpcd wsbrd; do echo $p; grep -E 'VmRSS|VmPeak' /proc/$(pidof $p)/status; done | tee ~/evidencias/IS-01_memoria.log
   free -h | tee -a ~/evidencias/IS-01_memoria.log
   ```

**Guardar:** los tres logs y una tabla con la CPU y la memoria promedio y máxima de cada proceso.
**Aprobada si:** se obtienen los valores y la memoria no crece sin parar.

### IS-02 — Uso del canal y puertos

**Pasos:**
1. Contadores antes:
   ```bash
   { date; ip -s link show tun0; } | tee ~/evidencias/IS-02_antes.log
   ```
2. Enviar N reportes conocidos (por ejemplo 20).
3. Contadores después (`IS-02_despues.log`). La diferencia de bytes RX/TX dividida entre N da los bytes por reporte.
4. Puertos en uso:
   ```bash
   sudo ss -tulpn | tee ~/evidencias/IS-02_puertos.log
   ```

**Guardar:** los tres logs y el cálculo de bytes por reporte.
**Aprobada si:** se ve el UDP 1234 (centro.py) y el TCP 8080 (panel), y los contadores cuadran con los reportes enviados.

### IS-03 — Acceso a periféricos (VCOM del kit y UART3 de la Pi 4)

**Pasos en el PC del centro:**
```bash
sudo timeout 30 strace -f -tt -e trace=openat,read,write -p $(pidof cpcd) -o ~/evidencias/IS-03_strace_cpcd.log
```
Durante esos 30 s, enviar un reporte.
También se puede ver quién tiene abierto el puerto del kit: `sudo lsof /dev/ttyACM0 | tee ~/evidencias/IS-03_lsof.log`.

**Pasos en la Raspberry Pi 4:** lo mismo con el programa del punto y `/dev/ttyAMA3`.

**Guardar:** los logs.
**Aprobada si:** se ven las lecturas y escrituras sobre el puerto serie cuando pasa un reporte.

### IS-04 — Fugas de memoria (valgrind)

**Pasos:** detener el cpcd normal y correrlo bajo valgrind unos 5 minutos con tráfico:
```bash
sudo valgrind --leak-check=full --log-file=$HOME/evidencias/IS-04_valgrind_cpcd.log cpcd --conf /usr/local/etc/cpcd.conf
```
Terminarlo con `Ctrl+C`. Bajo valgrind el programa va más lento; si el radio pierde el enlace, anotarlo como observación.

**Guardar:** el log de valgrind (la sección *LEAK SUMMARY*).
**Aprobada si:** *definitely lost* es 0 bytes o se explica.

---

## 8. Robustez (RB)

| ID | Qué hacer | Qué guardar | Aprobada si |
|---|---|---|---|
| RB-01 | Con 3 reportes en PENDIENTE en el punto, detener el centro (o desconectar el kit); esperar 2 min y volver a arrancarlo | Log de `centro.py` y `ver.py` después | Llegan los 3, sin duplicados |
| RB-02 | Desconectar y reconectar la alimentación del radio del punto; enviar un reporte | Log del programa del punto | El punto vuelve a abrir el socket y el reporte llega |
| RB-03 | Enviar un reporte con un detalle de 120 caracteres | Log del centro y captura del panel | Se corta, pero el centro no falla |
| RB-04 | Enviar mensajes mal formados (`LANUBIA\|abc`, vacío, binario) | Log del centro | Responde `ERR` o los guarda como mensajes libres, sin caerse |
| RB-05 | Ráfaga de 20 reportes en 1 minuto | Log del centro y `ver.py` | Llegan los 20, sin avisos falsos de turnos faltantes |
| RB-06 | 1 hora con un reporte por minuto (script en el punto) | Log del centro, `IS-01` al principio y al final | 60 de 60 y memoria estable |

---

## 9. Mediciones (ME)

### ME-01 — Señal y pérdida según la distancia

**Pasos:**
1. Centro fijo. Llevar el repetidor (con batería) a 5, 10, 25, 50, 100 m… en línea recta y anotar si hay línea de vista.
2. En cada punto, esperar a que esté unido y medir desde el PC con `medir_alcance.py` (o `ping -c 50`). Tomar el RSSI del log de wsbrd (o de `wisun_nodos.py`).
3. Seguir hasta que el nodo se pierda.

**Guardar:** `ME-01_rssi_distancia.csv` con las columnas `distancia_m, linea_de_vista, rssi_dbm, perdida_pct, latencia_prom_ms`, una foto de cada ubicación y la ubicación aproximada (mapa o GPS del celular).

### ME-02 — Latencia por número de saltos

Usar los resultados de IT-02 (1 salto) y de IT-05 (2 saltos), con `ping -c 100` cada uno. **Guardar:** `ME-02_latencia.csv`.

### ME-03 — Tiempo de unión y de recuperación

Usar los tiempos cronometrados en IT-01 (3 repeticiones) y en IT-05 (3 repeticiones). **Guardar:** `ME-03_tiempos.csv` con el promedio y el máximo.

### ME-04 — Capacidad (throughput)

Ráfagas de 10, 20, 40 y 80 reportes por minuto. **Guardar:** `ME-04_capacidad.csv` (enviados, recibidos, % pérdida). La capacidad es la mayor tasa sin pérdidas.

### ME-05 — Usabilidad

Una persona ajena al proyecto envía un reporte desde su celular, sin explicaciones. **Guardar:** tiempo, si lo logró y sus comentarios (sin datos personales). **Aprobada si** lo logra sola.

---

## 9b. Carcasa (CA)

### CA-01 — Inspección de la carcasa

**Pasos:**
1. Montar los equipos en la carcasa (Raspberry Pi 4 + módulo del punto; si aplica, el kit del centro y los repetidores).
2. Revisar con una lista: los equipos quedan fijos, la antena sale o no queda tapada por metal, los conectores (USB, alimentación, UART) se alcanzan sin desarmar, los LEDs o la pantalla se ven y hay ventilación.
3. Con la Pi 4 cerrada en la caja 30 minutos funcionando:
   ```bash
   for i in $(seq 1 30); do date +%T; vcgencmd measure_temp; sleep 60; done | tee ~/evidencias/CA-01_temperatura.log
   ```

**Guardar:** la lista revisada, fotos de la carcasa (abierta, cerrada y con los conectores) y `CA-01_temperatura.log`.
**Aprobada si:** se cumple toda la lista y la Pi 4 no pasa de unos 80 °C (cuando empieza a bajar su velocidad).

### CA-02 — La red funciona con la caja cerrada

**Pasos:** desde el PC del centro, `ping -c 50` al radio del punto con la caja abierta y luego cerrada, sin mover los equipos. Anotar el RSSI del log de wsbrd en los dos casos.
**Guardar:** `CA-02_abierta.log`, `CA-02_cerrada.log` y los dos valores de RSSI.
**Aprobada si:** la pérdida y la señal son parecidas (diferencia de pocos dB).

---

## 10. Entrega de la evidencia

1. Copiar la carpeta `~/evidencias` del PC del centro (y la de la Pi 4) a `Proyecto_3_WiLink/Documentos/Resultados_Pruebas/` del repositorio, por USB o con `scp`.
2. Revisar que ningún archivo tenga claves (`binding.key`, llaves privadas, contraseñas, PIN).
3. Pasar cada hoja de registro al [Documento 2](02_Matriz_verificacion_y_plan_de_pruebas.md): actualizar *Estado*, *Implementa*, *Prueba* y *Evidencia* en la matriz, y agregar los resultados en la sección 5.
4. Las fotos van a `Imagenes/`; los clips de video, a la carpeta del video final (no a Git).
