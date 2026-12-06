# Guía de ejecución de las pruebas — WiLink

Esta guía explica, para cada prueba de la [matriz de verificación](02_Matriz_verificacion_y_plan_de_pruebas.md), **qué hay que hacer, qué se debe guardar y cuándo se aprueba**.

## Arquitectura que se prueba (V2)

| Parte | Equipo | Qué hace |
|---|---|---|
| **Centro de recepción** | **PC con Linux** + kit Silicon Labs FG25-PK6011A (placa BRD4002A + radio BRD4270B, ID …2361) conectado por USB | El kit es el radio del enrutador de borde Wi-SUN (firmware RCP, *radio coprocesador*). En el PC corren `cpcd` (enlace cifrado con el radio), `wsbrd` (enrutador de borde) y `centro.py` (receptor de reportes y panel web). **El centro no usa ninguna Raspberry.** |
| **Punto de acceso GT01 «LaNubia»** | Raspberry Pi 4 + módulo WS8858FLS **d0de** | Red Wi-Fi `RED-EMERGENCIA-GT01` con el portal donde la gente llena el reporte. El servicio `gt-mesh` de la Pi le pasa cada reporte al radio d0de por la UART3 (`/dev/ttyAMA3`), y el radio lo envía al centro por la malla. |
| **Repetidores** | Módulos WS8858FLS **d0df** (Repetidor 1) y **d117** (Repetidor 2) | Solo retransmiten dentro de la malla Wi-SUN. |

Todos los módulos WS8858FLS (punto y repetidores) tienen el firmware `nodo_socket.s37`.

Salvo que se diga otra cosa, los comandos se ejecutan **en el PC del centro**. Lo que se hace en la Pi 4 del punto de acceso está marcado como **"en la Pi 4 del punto"** y se coordina con el encargado del punto, porque la Pi atiende personas conectadas a su Wi-Fi.

**Contenido:** [0. Antes de empezar](#0-antes-de-empezar) · [1. Radios](#1-radios-ut-rf) · [2. Enlace computador ↔ radio y programa del punto](#2-enlace-computador--radio-y-programa-del-punto-ut-sbc-ut-pt-y-ut-pa) · [3. Red Wi-SUN](#3-red-wi-sun-it-01-a-it-05-it-11-a-it-13) · [4. Programas del centro](#4-programas-del-centro-ut-sw) · [5. De extremo a extremo y panel](#5-de-extremo-a-extremo-y-panel-it-06-a-it-09-it-14-e-it-15) · [6. Producto](#6-producto-arranque-puesta-en-marcha-bring-up-restablecimiento-de-fábrica-factory-reset-y-sensado) · [7. Instrumentación por software](#7-instrumentación-por-software-is) · [8. Robustez y seguridad](#8-robustez-y-seguridad-rb-y-sg) · [9. Mediciones](#9-mediciones-me) · [10. Carcasa](#10-carcasa-ca) · [11. Entrega de la evidencia](#11-entrega-de-la-evidencia)

---

## 0. Antes de empezar

### 0.1 Qué se guarda en cada prueba

| Tipo | Formato | Ejemplo | ¿Se sube al repositorio? |
|---|---|---|---|
| **Salida de la terminal** (registro) | `.log` (texto) | `UT-SBC-04_wsbrd.log` | Sí, en `Resultados_Pruebas/` |
| **Captura de pantalla** | `.png` | `IT-06_panel_radicado.png` | Sí, en `Resultados_Pruebas/` |
| **Foto del montaje** | `.jpg` (reducida a unos 1600 px) | `ME-01_repetidor_50m.jpg` | Sí, en `Imagenes/` |
| **Tabla de mediciones** | `.csv` | `ME-01_rssi_distancia.csv` | Sí, en `Resultados_Pruebas/` |
| **Fragmento de video** | `.mp4` | `FR-01_restablecimiento.mp4` | **No** (se usa para el video final) |
| **Ficha de la prueba** | Fila en la sección 4 del Documento 2 | — | Sí |

**Nombre de los archivos:** `<ID>_<descripcion_corta>.<ext>`, sin espacios ni tildes.

### 0.2 Ficha de cada prueba

Anoten esto en cada ejecución. Después se pasa al [Documento 2, sección 4](02_Matriz_verificacion_y_plan_de_pruebas.md#4-resultados).

```
ID:             IT-05
Fecha y hora:   2026-12-05 15:40
Implementó:     (quien hizo la función)
Probó:          (quien ejecuta la prueba; distinto de quien la implementó)
Equipos:        PC + kit 2361 (centro) · Pi 4 + d0de (punto LaNubia) · d0df (repetidor 1) · d117 (repetidor 2)
Firmware:       wisun_rcp_centro.s37 (SHA256 07166137…) · nodo_socket.s37 (SHA256 d4193ee1…)
Resultado:      Aprobada / Fallida / Parcial
Valores:        (latencia, tiempos, intensidad de señal…)
Observaciones:  (lo raro, lo que falló, lo que se repitió)
Evidencia:      IT-05_antes.log, IT-05_despues.log
```

### 0.3 Preparación (una sola vez)

1. Instalar las herramientas de inspección en el PC del centro:
   ```bash
   sudo apt install strace valgrind picocom netcat-openbsd lsof
   ```
   En la Pi 4 del punto se necesita `picocom` (y `strace` para IS-03).
2. Crear la carpeta de evidencias en el PC del centro (y en la Pi 4 del punto, para lo que se tome allá):
   ```bash
   mkdir -p ~/evidencias
   ```
3. Al **comienzo** de cada registro, escribir la fecha con `date`, y usar siempre `2>&1` para que los errores también queden en el archivo (muchos programas, como `commander`, escriben los errores por una salida aparte):
   ```bash
   { date; comando; } 2>&1 | tee ~/evidencias/<ID>_<nombre>.log
   ```
   Para agregar a un archivo que ya existe, usar `tee -a`.
4. Tener un **cronómetro** (el del celular) para las pruebas de tiempo.
5. Si van a grabar el video final, graben fragmentos de las pruebas marcadas con 🎥.
6. **Poner en hora la Pi 4 del punto**, que no tiene reloj propio ni acceso a NTP (el 4-dic iba ~85 min atrasada). Sin esto, las horas de la Pi y del centro no se pueden comparar:
   ```bash
   sudo date -s "AAAA-MM-DD HH:MM:SS"    # con la hora del PC del centro; se pierde al apagar
   ```
   Mientras tanto, para medir tiempos de extremo a extremo usen el **cronómetro** o solo la hora del centro.

> ⚠️ **En la consola del radio nunca usar `wisun reset`: borra la configuración.** Para reconectar el radio se usa `wisun disconnect` y luego `wisun join_fan11`.

### 0.4 Dónde está cada cosa (PC del centro)

Las rutas son las de este repositorio. En cada terminal, definir primero dónde está la carpeta `Proyecto_3_WiLink` en el PC del centro:
```bash
WILINK=~/ruta/al/repositorio/Proyecto_3_WiLink
FW=$WILINK/Codigo/Firmware_EFR32FG25/imagenes
NODOS=$WILINK/Codigo/Scripts/wisun_nodos.py
```

| Qué | Ruta |
|---|---|
| Programas del centro (`centro.py`; ahí se crea `reportes.db`) y sus pruebas (`tests/`) | `$WILINK/Codigo/Centro_PC/` |
| Herramientas del centro (`probar.py`, `ver.py`) | `$WILINK/Codigo/Centro_PC/herramientas/` |
| Programa del punto (copia de la Pi), sus pruebas (`tests/`) y `pruebas/probar_organismos.py` | `$WILINK/Codigo/Punto_Acceso_RPi4/` |
| Programas de la red (`wisun_nodos.py`, `tiempo_union.py`, `medir_alcance.py`, `revisar.sh`) | `$WILINK/Codigo/Scripts/` |
| Firmware listo para grabar (`wisun_rcp_centro.s37`, `nodo_socket.s37`, `SHA256SUMS`) | `$WILINK/Codigo/Firmware_EFR32FG25/imagenes/` |
| Configuración de la red y de los servicios | `$WILINK/Codigo/Configuracion/` (ver su `README.md`) |

### 0.5 La red del centro corre como servicio (systemd)

La red del centro se arranca con los servicios `cpcd` y `wisun-borderrouter` (no se encienden solos al prender el PC):
```bash
sudo systemctl start wisun-borderrouter        # arranca cpcd y luego wsbrd
sudo systemctl stop wisun-borderrouter cpcd    # apaga la red
journalctl -u cpcd -u wisun-borderrouter -f    # ver los mensajes en vivo
bash $WILINK/Codigo/Scripts/revisar.sh         # revisión rápida: red, receptor, panel y radios
```

- **Evidencia de cpcd y wsbrd:** cuando la red corre como servicio, el registro se saca de `journalctl`, por ejemplo:
  ```bash
  journalctl -u cpcd -u wisun-borderrouter --since "10 min ago" --no-pager | tee ~/evidencias/<ID>_red.log
  ```
- **Nunca correr `cpcd` o `wsbrd` a mano con los servicios encendidos:** quedarían dos programas peleando por el puerto del kit. Antes de cualquier prueba que los arranque a mano (UT-SBC-02 a 04, IS-04), apagar los servicios.
- **Arranque por D-Bus:** el panel (`centro.py`) y `wisun_nodos.py` le preguntan a wsbrd por D-Bus, y eso puede **arrancar la red sola**. Mientras se programa con el kit o se corre algo a mano, no tener abiertos ni el panel ni `wisun_nodos.py`.

---

## 1. Radios (UT-RF)

### UT-RF-01 / UT-RF-02 — Grabar y verificar el firmware

**Objetivo:** comprobar que cada radio tiene el firmware correcto y que la grabación quedó completa.

El mismo kit sirve de radio del centro y de programador de los módulos. **Pasos (en el PC, con Simplicity Commander):**
1. Apagar la red (se cae para todos), cerrar el panel y `wisun_nodos.py` (ver [0.5](#05-la-red-del-centro-corre-como-servicio-systemd)) y cerrar cualquier `commander rtt connect` abierto:
   ```bash
   sudo systemctl stop wisun-borderrouter cpcd
   ```
2. **UT-RF-01, radio del centro** (con la BRD4270B puesta en el kit). Leer el identificador único (debe terminar en **2361**), grabar y verificar:
   ```bash
   { date; commander device info --serialno <serie-del-kit>; } 2>&1 | tee ~/evidencias/UT-RF-01_kit_2361.log
   commander flash  $FW/wisun_rcp_centro.s37 --serialno <serie-del-kit> 2>&1 | tee -a ~/evidencias/UT-RF-01_kit_2361.log
   commander verify $FW/wisun_rcp_centro.s37 --serialno <serie-del-kit> 2>&1 | tee -a ~/evidencias/UT-RF-01_kit_2361.log
   ```
   Si se reprogramó el radio del centro, hay que repetir la vinculación cifrada (UT-SBC-03).
3. **UT-RF-02, módulos WS8858FLS** (punto y repetidores). Desconectar el USB, **retirar la BRD4270B** y cablear el módulo (VDD → VRF, GND, DIO → F0, CLK → F1, NRST → F4). Conectar el USB y comprobar que el identificador **no** termina en 2361 (si termina en 2361, **detenerse**: se está apuntando al radio del centro):
   ```bash
   { date; commander device info --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56; } 2>&1 | tee ~/evidencias/UT-RF-02_d0de.log
   commander flash  $FW/nodo_socket.s37 --masserase --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56 2>&1 | tee -a ~/evidencias/UT-RF-02_d0de.log
   commander verify $FW/nodo_socket.s37 --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56 2>&1 | tee -a ~/evidencias/UT-RF-02_d0de.log
   ```
   Repetir con cada módulo: un registro por radio (`UT-RF-02_d0de.log`, `UT-RF-02_d0df.log`, `UT-RF-02_d117.log`).
4. Desconectar el USB, volver a poner la BRD4270B, conectar el USB y arrancar la red: `sudo systemctl start wisun-borderrouter`.
5. Comprobar las huellas de las imágenes:
   ```bash
   { date; cd $FW && sha256sum -c SHA256SUMS; } 2>&1 | tee ~/evidencias/UT-RF-00_sha256.log
   ```

**Guardar:** un registro por radio con el identificador único (*Unique ID*), el resultado de `flash` y el de `verify`, y `UT-RF-00_sha256.log`.
**Aprobada si:** el identificador es el esperado, `verify` termina sin errores y las huellas dicen `La suma coincide` (o `OK`).

### UT-RF-03 — Consola del radio de un nodo

**Objetivo:** comprobar que el nodo arranca y se une a la red.

**Pasos:**
1. Con el centro listo, abrir la consola del radio:
   - **Radio del punto (d0de), en la Pi 4 del punto.** El servicio `gt-mesh` ocupa la UART, así que hay que detenerlo (avisando al encargado del punto):
     ```bash
     sudo systemctl stop gt-mesh
     sudo picocom -b 115200 /dev/ttyAMA3 --logfile ~/evidencias/UT-RF-03_consola_d0de.log
     ```
   - **Repetidores (d0df, d117):** usar un adaptador USB-serie de 3,3 V en PA08/PA09, a 115200 baudios.
2. Escribir `wisun get wisun` cada minuto hasta que el estado de unión diga `join_state = Operational (5)` (es decir, *operativo*).
3. Salir con `Ctrl+A` `Ctrl+X`. En la Pi 4 del punto, volver a arrancar el servicio: `sudo systemctl start gt-mesh`.

**Guardar:** el registro de la consola y el tiempo que tardó en llegar a `Operational (5)`.
**Aprobada si:** llega a `Operational (5)`.

---

## 2. Enlace computador ↔ radio y programa del punto (UT-SBC, UT-PT y UT-PA)

Es el requisito **"Comunicación SBC – microcontrolador"** del enunciado (SBC: el computador que maneja el radio). Hay dos enlaces:
- **Centro:** el **PC con Linux** ↔ el radio del kit, por USB (puerto serie virtual del kit, 921600 baudios, con control de flujo), usando `cpcd`. Pruebas UT-SBC-01 a 04.
- **Punto de acceso:** la **Pi 4** ↔ el radio d0de, por la UART3 (115200 baudios, sin control de flujo). Pruebas UT-SBC-05, UT-PT-01 y UT-PT-02.

### UT-SBC-01 — El PC reconoce el kit

**Objetivo:** mostrar que el kit aparece siempre con la misma ruta y que el USB está estable.

**Pasos:**
```bash
{ date; ls -l /dev/serial/by-id/; ls -l /dev/ttyACM*; journalctl -k --since "1 hour ago" | grep -i "usb disconnect"; } 2>&1 | tee ~/evidencias/UT-SBC-01_kit_usb.log
```

**Guardar:** el registro y una **foto** del kit (BRD4002A + BRD4270B con antena) conectado al PC.
**Aprobada si:** aparece la ruta `usb-Silicon_Labs_J-Link_Pro_OB_border_router_000440331480-if00` y no hay desconexiones recientes (`usb disconnect`).

### UT-SBC-02 — cpcd se comunica con el radio

Esta prueba (y UT-SBC-03 y UT-SBC-04) arranca los programas **a mano**, para que todo su arranque quede en el registro. Primero hay que apagar los servicios y cerrar el panel y `wisun_nodos.py` ([0.5](#05-la-red-del-centro-corre-como-servicio-systemd)):
```bash
sudo systemctl stop wisun-borderrouter cpcd
```

**Pasos (terminal 1 del PC):**
```bash
{ date; sudo cpcd --conf /usr/local/etc/cpcd.conf; } 2>&1 | tee ~/evidencias/UT-SBC-02_cpcd.log
```
Esperar a que muestre la versión del radio y dejarlo corriendo para las pruebas siguientes. Al terminar las pruebas manuales, cerrar `wsbrd` y `cpcd` con `Ctrl+C` y volver a los servicios con `sudo systemctl start wisun-borderrouter`.

**Guardar:** el registro, en el que deben verse la versión del radio (CPC y aplicación), la velocidad (921600), el control de flujo y que el enlace está cifrado.
**Aprobada si:** arranca sin el aviso `secondary seems unresponsive` (el radio no responde) ni errores de entrada/salida.

### UT-SBC-03 — Vinculación cifrada (ECDH)

**Cuándo:** en un equipo nuevo, después de reprogramar el radio del centro o después de un restablecimiento de fábrica (forma parte de BU-01 y FR-02). Con los servicios apagados y **sin** otro `cpcd` corriendo:
```bash
sudo mkdir -p /root/.cpcd
{ date; sudo cpcd --conf /usr/local/etc/cpcd.conf --bind ecdh; } 2>&1 | tee ~/evidencias/UT-SBC-03_vinculacion.log
```
**Guardar:** el registro con el mensaje `Binding successful` (vinculación exitosa). **No** guardar ni copiar `binding.key`.

### UT-SBC-04 — Enrutador de borde listo

**Pasos (terminal 2 del PC):**
```bash
{ date; sudo wsbrd -F /etc/wsbrd.conf; } 2>&1 | tee ~/evidencias/UT-SBC-04_wsbrd.log
```
Dejarlo corriendo. En otra terminal:
```bash
{ date; ip -br addr show tun0; } 2>&1 | tee ~/evidencias/UT-SBC-04_tun0.log
```
Para las pruebas siguientes (IT-01, IT-05, ME-01) se puede seguir con este wsbrd manual o volver a los servicios; en ese caso, el registro de wsbrd se saca con `journalctl` ([0.5](#05-la-red-del-centro-corre-como-servicio-systemd)).

**Guardar:** el registro completo de la sesión (se cierra al terminar las pruebas) y `UT-SBC-04_tun0.log`.
**Aprobada si:** aparece el mensaje `Wi-SUN Border Router is ready` (enrutador de borde listo) y `tun0` tiene la dirección `fd12:3456::b635:22ff:fe98:2361/64`.

### UT-SBC-05 — La Pi 4 del punto se comunica con su radio

**Pasos (en la Pi 4 del punto):**
```bash
{ date; grep -n uart /boot/firmware/config.txt; ls -l /dev/ttyAMA3; } 2>&1 | tee ~/evidencias/UT-SBC-05_uart3.log
```
Después, con `gt-mesh` corriendo, ver en su registro cómo abre el socket y le dicta un reporte al radio:
```bash
journalctl -u gt-mesh --since "10 min ago" --no-pager | tee -a ~/evidencias/UT-SBC-05_uart3.log
```

**Guardar:** el registro y una **foto** del cableado Pi 4 ↔ módulo (pines 7 y 29).
**Aprobada si:** existe `/dev/ttyAMA3` y en el registro aparecen `[Socket created: N]`, el `socket_write` y la respuesta del radio. *Aprobada el 4-dic.*

### UT-PT-01 — Autoprueba del programa del punto

**Objetivo:** probar `mesh.py` sin radio ni centro reales: la autoprueba usa su propia base, su propio servidor de la API en el puerto 18000, un registro en `/tmp` y un simulador (`mesh_sim.py`) que imita el firmware del radio y el centro V2.

**Pasos (en la Pi 4 del punto):**
```bash
sudo /opt/gt/tools/mesh-selftest.sh 2>&1 | tee ~/evidencias/UT-PT-01_autoprueba.log
```

**Guardar:** el registro.
**Aprobada si:** todas las comprobaciones salen OK. *El 4-dic dio 26/26.*

### UT-PT-02 — El punto respeta un `ERR` del centro

**Pasos:** enviar desde el portal un reporte que el centro rechace (por ejemplo, un campo inválido; definir cuál con el código de `formato.py`). Revisar el estado del reporte en el panel de la Pi y en el registro de `gt-mesh`.
**Guardar:** el registro de `gt-mesh`, la línea del centro con el `ERR` y una captura del panel de la Pi.
**Aprobada si:** el reporte queda `rechazado`, con el motivo, y la Pi no lo reintenta.

### UT-PA-01 a UT-PA-04 — Pruebas automáticas del punto

**Objetivo:** probar sin radio y con una base temporal la tabla de situaciones (UT-PA-01, `test_situaciones.py`), `mesh.py` (UT-PA-02, `test_mesh.py`), la API del portal (UT-PA-03, `test_main.py`) y el contrato con el centro (UT-PA-04: cada mensaje que arma el punto lo acepta `formato.py` del centro).

**Pasos (en el PC o en la Pi 4):**
```bash
cd $WILINK/Codigo/Punto_Acceso_RPi4 && python3 -m unittest discover -s tests -v 2>&1 | tee ~/evidencias/UT-PA_unittest.log
```
Las 20 pruebas de `test_main.py` necesitan FastAPI y httpx; sin ellas se **saltan**. En el PC se instalan en un entorno temporal:
```bash
python3 -m venv /tmp/venv-gt && /tmp/venv-gt/bin/pip install -r $WILINK/Codigo/Punto_Acceso_RPi4/requirements.txt httpx
```
```bash
cd $WILINK/Codigo/Punto_Acceso_RPi4 && /tmp/venv-gt/bin/python -m unittest discover -s tests -v 2>&1 | tee ~/evidencias/UT-PA_unittest.log
```

**Guardar:** el registro.
**Aprobada si:** las 59 terminan en `OK`, sin saltadas. *En el PC (6-dic): 59 OK. Falta correrlas en la Pi.*

---

## 3. Red Wi-SUN (IT-01 a IT-05, IT-11 a IT-13)

### IT-01 — Unión de un nodo 🎥

**Objetivo:** ver el proceso completo de autenticación y medir cuánto tarda.

**Pasos:**
1. Con la red del centro lista y el nodo apagado, anotar la hora exacta del PC (`date +%T`).
2. Encender el nodo y arrancar el cronómetro.
3. Seguir en el registro de wsbrd las etapas: **EAPOL** (autenticación), **DHCP** (dirección IPv6) y **DAO** (ruta dentro de la malla).
4. Detener el cronómetro cuando el nodo aparezca en:
   ```bash
   { date; python3 $NODOS; } 2>&1 | tee -a ~/evidencias/IT-01_nodos.log
   ```
5. Sacar los tiempos de cada etapa del registro de wsbrd (con la hora del paso 1):
   ```bash
   python3 $WILINK/Codigo/Scripts/tiempo_union.py --desde <HH:MM:SS> 2>&1 | tee -a ~/evidencias/IT-01_tiempos.log
   ```
6. Repetirlo **3 veces** con el mismo nodo (apagar, esperar 1 minuto y encender).

**Guardar:** `IT-01_nodos.log`, `IT-01_tiempos.log` y los 3 tiempos del cronómetro (van a ME-03).
**Aprobada si:** el nodo se une en menos de 5 minutos.

### IT-02 — Ping del centro a cada radio

```bash
{ date; ping -c 100 -W 10 fd12:3456::4e97:a1ff:fe68:d0df; } 2>&1 | tee ~/evidencias/IT-02_ping_d0df.log
{ date; ping -c 100 -W 10 fd12:3456::4e97:a1ff:fe68:d117; } 2>&1 | tee ~/evidencias/IT-02_ping_d117.log
{ date; ping -c 100 -W 10 fd12:3456::4e97:a1ff:fe68:d0de; } 2>&1 | tee ~/evidencias/IT-02_ping_d0de.log
```
`-W 10` espera hasta 10 s cada respuesta, para que no cuente como perdido un paquete que solo llegó tarde.
**Guardar:** los registros; la última línea trae el porcentaje de pérdida y la latencia mínima, promedio y máxima.
**Aprobada si:** la pérdida es menor del 5 %. Anoten los valores, porque se usan en ME-02. Referencia del 4-dic: d0df respondió en 323–365 ms con 0 % de pérdida; el punto d0de, a −91/−96 dBm, en ~2,3 s (entre 0,1 y 5,7 s).

### IT-03 — UDP del centro al nodo (eco)

El firmware `nodo_socket` trae un **servidor de eco UDP en el puerto 1234** (y uno TCP en el 4567) que arranca solo: todo lo que recibe lo devuelve a quien lo envió.

**Pasos:**
1. En el PC del centro, enviar un texto al repetidor y al radio del punto:
   ```bash
   { date; echo "Hola_desde_el_centro" | nc -6 -u -w 10 fd12:3456::4e97:a1ff:fe68:d0df 1234; } 2>&1 | tee ~/evidencias/IT-03_eco.log
   { date; echo "Hola_desde_el_centro" | nc -6 -u -w 10 fd12:3456::4e97:a1ff:fe68:d0de 1234; } 2>&1 | tee -a ~/evidencias/IT-03_eco.log
   ```
2. Debe volver el mismo texto. Con el enlace débil del punto puede tardar varios segundos; si no vuelve, repetirlo.

**Guardar:** el registro.
**Aprobada si:** el eco vuelve idéntico.

### IT-04 — UDP del punto al centro (reporte con radicado)

**Pasos:**
1. Terminal 3 del PC (sin `sudo`: los puertos 1234 y 8080 no lo necesitan, y con `sudo` la base de datos queda a nombre del administrador):
   ```bash
   cd $WILINK/Codigo/Centro_PC && { date; python3 centro.py; } 2>&1 | tee ~/evidencias/IT-04_centro.log
   ```
2. En la Pi 4 del punto, abrir la consola del radio d0de como en UT-RF-03 (con `gt-mesh` detenido) y escribir:
   ```
   wisun udp_client
   wisun socket_write <N> fd12:3456::b635:22ff:fe98:2361 1234 LANUBIA|900|T1|C0|Prueba|Sin_nombre||Prueba_IT04
   wisun socket_read <N>
   ```
   `<N>` es el número que muestra `udp_client` en `[Socket created: N]`. Usar un turno alto (900 o más) para no chocar con los turnos reales del punto, y **otro turno** cada vez que se repita la prueba (901, 902…). Si `socket_read` no trae nada, repetirlo durante 40 s: con el enlace débil la respuesta puede tardar. Al terminar: `wisun socket_close <N>`, salir de `picocom` y `sudo systemctl start gt-mesh`.
3. Debe volver `OK|LANUBIA|900|CR-NNNN`.

*El 4-dic la prueba manual dio `OK|LANUBIA|900|CR-0011`, y los 7 reportes de `gt-mesh` recibieron radicado.*

**Guardar:** el registro de la consola del radio y `IT-04_centro.log`.
**Aprobada si:** el centro asigna un radicado y el radio del punto recibe el `OK`.

### IT-05 — Malla de varios saltos y recuperación 🎥

**Objetivo:** demostrar que el punto llega al centro a través de un repetidor y que la red se reorganiza sola.

**Lo que pasó el 4-dic:** con d0df más cerca del punto (−67/−73 dBm desde el centro) y el radio del punto reconectado, el punto **siguió escogiendo al centro como padre**: para RPL el enlace directo, aunque débil (−93 dBm), sale más barato que dos saltos. Mover solo el repetidor no basta.

**Pasos:**
1. Obligar al punto a ir por d0df. En orden de preferencia:
   - Ubicar el punto (Pi 4 + d0de) donde **no** alcance al centro, pero sí a d0df (más lejos, detrás de paredes).
   - O, en la consola del radio del punto (`gt-mesh` detenido): `wisun mac_deny <MAC-del-centro>`, **sin `wisun save`**, y luego `wisun disconnect` + `wisun join_fan11`. El punto queda sin red unos 2 minutos mientras se une otra vez.
   - El firmware del radio no muestra vecinos: para saber qué padre tomó, mirar `ip_address_primary_parent` en `wisun get wisun` o la ruta en `wisun_nodos.py`.
2. Esperar a que se una y registrar la ruta:
   ```bash
   { date; python3 $NODOS; } 2>&1 | tee ~/evidencias/IT-05_antes.log
   ping -c 20 -W 10 fd12:3456::4e97:a1ff:fe68:d0de 2>&1 | tee -a ~/evidencias/IT-05_antes.log
   ```
   Debe decir que d0de llega por el Repetidor 1 (d0df), con 2 saltos.
3. **Acercar el punto al centro** (o quitar el `mac_deny` con `wisun mac_allow` y reconectar) y **apagar el repetidor**. Arrancar el cronómetro.
4. Repetir el ping cada 30 s hasta que vuelva a responder. Detener el cronómetro.
5. Registrar la nueva ruta: `{ date; python3 $NODOS; } 2>&1 | tee ~/evidencias/IT-05_despues.log`.

**Guardar:** los dos registros, el tiempo de recuperación y una **foto** de la ubicación de los equipos.
**Aprobada si:** primero hay 2 saltos y, después de apagar el repetidor, el punto vuelve a responder directo al centro.

### IT-11 — Desconexión del USB del kit

**Objetivo:** comprobar qué pasa si el kit se desconecta del PC (la falla que más problemas dio en V2) y que la red vuelve.

**Pasos:**
1. Con la red funcionando, desconectar el USB del kit 10 s y volver a conectarlo.
2. Guardar lo que pasó en el sistema y en los servicios:
   ```bash
   { date; journalctl -k --since "5 min ago"; journalctl -u cpcd -u wisun-borderrouter --since "5 min ago" --no-pager; } 2>&1 | tee ~/evidencias/IT-11_usb.log
   ```
3. **Qué se espera hoy:** `cpcd.service` está atado al kit, así que se detiene al desconectarlo, y wsbrd cae con él. Al reconectar, los servicios **no** vuelven solos. Arrancarlos con `sudo systemctl start wisun-borderrouter` y cronometrar hasta que los nodos vuelvan a aparecer en `wisun_nodos.py`. Si más adelante se hace que arranquen solos al conectar el kit, esta prueba debe comprobarlo sin arrancarlos a mano.

**Guardar:** el registro y el tiempo hasta que los nodos vuelven.
**Aprobada si:** los nodos vuelven a unirse sin tocar los radios.

### IT-12 — Reintentos con un enlace débil

**Objetivo:** demostrar que ningún reporte se pierde ni se duplica aunque se pierdan datagramas.

**Pasos:**
1. Con el punto en su enlace normal (o más lejos, para empeorarlo), enviar 5 o más reportes desde el portal.
2. Esperar a que todos queden `synced` en la Pi (puede tardar varios minutos: espera de 40 s y reintentos a 1, 2, 4, 8 y 10 min).
3. Contrastar, reporte por reporte, los **intentos** de la Pi (registro de `gt-mesh` o su base) con las **recepciones** del centro (columna `recepciones` de su base, o `ver.py`).

**Guardar:** el registro de `gt-mesh`, la salida de `ver.py` y una tabla `IT-12_reintentos.csv` con `reporte, radicado, intentos_pi, recepciones_centro`, como la de la sección 4.2 del Documento 2.
**Aprobada si:** todos los reportes tienen radicado y ninguno aparece dos veces en el centro. *Aprobada el 4-dic: 7/7, con 7 de 14 envíos reintentados y NUBIA-000005 recibido 2 veces con el mismo CR-0004.*

### IT-13 — Arranque automático del punto

**Pasos:** apagar y encender la Pi 4 del punto. Cronometrar hasta que el portal responda desde un celular.
```bash
{ date; systemctl status gt-backend gt-mesh --no-pager; journalctl -b -u gt-backend -u gt-mesh --no-pager | head -100; } 2>&1 | tee ~/evidencias/IT-13_arranque_punto.log
```
**Guardar:** el registro y el tiempo de arranque.
**Aprobada si:** los dos servicios arrancan solos y el siguiente reporte llega al centro.

---

## 4. Programas del centro (UT-SW)

No necesitan radios: `centro.py` y `probar.py` corren en el mismo PC. `probar.py` simula un punto de encuentro llamado `ENEA` con sectores `S1`…`S5`; el centro acepta igual el punto `LANUBIA` con el sector escrito como texto.

### UT-SW-01 a UT-SW-04 — Formatos, duplicados, turnos y prioridades

**Pasos:**
1. Usar **una base de datos de prueba** (para no ensuciar la real) con la opción `--db`, y sin `sudo`.
2. Terminal A:
   ```bash
   cd $WILINK/Codigo/Centro_PC && rm -f /tmp/prueba.db && { date; python3 centro.py --db /tmp/prueba.db; } 2>&1 | tee ~/evidencias/UT-SW-01_centro.log
   ```
3. Terminal B:
   ```bash
   cd $WILINK/Codigo/Centro_PC
   { date; python3 herramientas/probar.py; } 2>&1 | tee ~/evidencias/UT-SW-01_probar.log
   echo "ENEA|1|T2|C1|S1|Carlos Gomez|Frente a la iglesia|Otro contenido" | nc -6 -u -w 2 ::1 1234 2>&1 | tee -a ~/evidencias/UT-SW-01_probar.log
   { date; python3 herramientas/ver.py --db /tmp/prueba.db; } 2>&1 | tee ~/evidencias/UT-SW-01_ver.log
   ```
   El `echo … | nc` envía el turno 1 **con otro contenido**, caso que `probar.py` no trae.
4. Revisar en la salida, mensaje por mensaje:
   - **UT-SW-01:** el formato completo y el corto reciben `OK`; el texto libre no recibe respuesta y queda en "Otros mensajes de radio"; el tipo inexistente (T9) recibe `ERR`.
   - **UT-SW-02:** el reenvío idéntico del turno 1 devuelve **el mismo** radicado; el turno 1 con otro contenido (el `nc`) crea un radicado nuevo con el aviso de turno repetido.
   - **UT-SW-03:** al saltar del 6 al 8 aparece el aviso de que falta el 7.
   - **UT-SW-04:** los reportes con C3 o C4 suben un nivel de prioridad.

**Guardar:** los tres registros y una captura del panel con los reportes de prueba.
**Aprobada si:** las 11 respuestas de `probar.py` y la del `nc` coinciden con lo esperado. Si alguna no coincide, anotar cuál.

### UT-SW-05 — El panel no ejecuta código recibido

**Pasos:** con el centro de prueba del paso anterior, enviar un reporte cuyo detalle sea código de página web:
```bash
echo "ENEA|20|T1|C1|S1|Prueba|x|<script>alert(1)</script>" | nc -6 -u -w 2 ::1 1234
```
**Guardar:** captura del panel donde se vea el texto tal cual.
**Aprobada si:** no aparece ninguna ventana emergente y se ve el texto literal.

### UT-SW-06 — Un solo receptor

**Pasos:** con `centro.py` corriendo, lanzar otro en una segunda terminal:
```bash
cd $WILINK/Codigo/Centro_PC && { date; python3 centro.py --db /tmp/prueba.db; } 2>&1 | tee ~/evidencias/UT-SW-06_segundo.log
```
**Guardar:** el registro del segundo, con el mensaje de puerto ocupado.
**Aprobada si:** el segundo termina con un mensaje claro y el primero sigue funcionando.

### UT-SW-07 — Pruebas unitarias automáticas

**Objetivo:** probar sin radios y con una base temporal `formato.py`, `almacen.py`, `receptor.py` y el estado que recibe el panel (`tests/test_formato.py`, `test_almacen.py`, `test_receptor.py` y `test_centro.py`, 54 pruebas).

```bash
cd $WILINK/Codigo/Centro_PC && python3 -m unittest discover -s tests -v 2>&1 | tee ~/evidencias/UT-SW-07_unittest.log
```
**Aprobada si:** todas terminan en `OK`. Un *fallo esperado* (`expected failure`) documenta un defecto abierto: hoy es el defecto 32 del Documento 2. *En el PC (6-dic): 53 OK y 1 fallo esperado.*

---

## 5. De extremo a extremo y panel (IT-06 a IT-09, IT-14 e IT-15)

### IT-06 — Portal del punto → centro → confirmación 🎥

Es la prueba más importante del video.

**Pasos:**
1. Red completa encendida (centro, repetidores y punto, con `gt-mesh` corriendo en la Pi 4) y `centro.py` corriendo con registro:
   ```bash
   cd $WILINK/Codigo/Centro_PC && { date; python3 centro.py; } 2>&1 | tee ~/evidencias/IT-06_centro.log
   ```
2. En el PC del centro (u otro equipo de su red local), abrir el panel `http://<ip-del-PC>:8080` y pulsar **"Activar sonido"**.
3. Un celular se conecta al Wi-Fi `RED-EMERGENCIA-GT01` (abierto) y llena un reporte en el portal.
4. Cronometrar desde que se pulsa "Enviar" hasta que el reporte aparece en **"Emergencias sin ver"** del panel, y desde ese momento hasta que en la Pi queda `synced` y el portal deja de mostrar "Enviado… esperando confirmación".

**Guardar:** capturas del portal (esperando y confirmado), captura del panel con el radicado, el registro de `centro.py`, el de `gt-mesh` (en la Pi 4: `journalctl -u gt-mesh --since "10 min ago" > ~/evidencias/IT-06_gt-mesh.log`) y los dos tiempos.
**Aprobada si:** el reporte llega con radicado `CR-…` desde `fd12:3456::4e97:a1ff:fe68:d0de` y queda confirmado en la Pi. *Aprobada el 4-dic: NUBIA-000007 → CR-0007, confirmado en ~72 s.*

### IT-07 — Marcar un reporte como visto

El panel actual tiene dos listas: **"Emergencias sin ver"** y **"Ya vistas"**. Cada reporte se atiende con el botón **"Visto"**.

**Pasos:** en el panel, marcar como visto el reporte de IT-06. Debe pasar de "Emergencias sin ver" a "Ya vistas", y en la terminal de `centro.py` debe salir `CR-… VISTO en el centro`. Después guardar el historial de cambios, que queda en la tabla `historial` de `reportes.db`. El panel no tiene una ruta `/api/historial`, así que se lee directamente de la base. Ejecutarlo desde `Codigo/Centro_PC`:
```bash
python3 -c "import sqlite3,time; c=sqlite3.connect('reportes.db'); [print(time.strftime('%F %T',time.localtime(r[5])),'CR-%04d'%r[0],r[1],'->',r[2],r[3],r[4]) for r in c.execute('SELECT n,estado_antes,estado_nuevo,por,nota,en FROM historial ORDER BY id')]" | tee ~/evidencias/IT-07_historial.txt
```
**Guardar:** capturas antes y después de marcarlo, el registro de `centro.py` y `IT-07_historial.txt`.
**Aprobada si:** el historial tiene una línea `CR-… nuevo -> visto` con la hora del clic.

### IT-08 — Estado de la red en el panel

**Pasos:** mirar el bloque **"Radios en la red"** del panel, apagar un repetidor y esperar unos 2 minutos (el centro le hace ping a cada radio cada 60 s).
**Guardar:** capturas antes y después.
**Aprobada si:** el radio apagado sale de la lista y aparece la nota de radios que no responden.

### IT-09 — Panel desde otro equipo sin internet

**Pasos:** desconectar el PC del centro de internet. Desde un celular o portátil conectado a la misma red local que el PC (sin datos móviles), abrir `http://<ip-del-PC>:8080`. La IP del PC se ve con `ip -br addr`.
**Guardar:** captura del celular y la lista de equipos que lo usan:
```bash
{ date; ip -br addr; ip neigh; sudo ss -tnp | grep 8080; } 2>&1 | tee ~/evidencias/IT-09_clientes.log
```
**Aprobada si:** el panel se usa desde el otro equipo sin internet.

### IT-14 — Policía (T7) de extremo a extremo

**Pasos:**
1. Red completa encendida y `centro.py` corriendo con registro (como en IT-06), guardado en `IT-14_centro.log`.
2. Desde un celular en `RED-EMERGENCIA-GT01`, en el portal elegir **Policía → «Robo en curso»** y escribir una descripción reconocible (por ejemplo, `Prueba IT-14`).
3. En la Pi 4 del punto, guardar el registro de `gt-mesh`: `journalctl -u gt-mesh --since "10 min ago" > ~/evidencias/IT-14_gt-mesh.log`.

**Guardar:** los dos registros y capturas del portal y del panel.
**Aprobada si:** por radio sale `LANUBIA|<turno>|T7|C0|…|Robo_en_curso:_…`, el reporte queda confirmado en la Pi y el panel lo muestra como **«Seguridad / Policía»** con el detalle `Robo en curso: …`. *Aprobada el 5-dic: NUBIA-000021 → CR-0022 (resumen de campo de la Pi).*

### IT-15 — Clientes del AP en `/api/health`

**Pasos (en la Pi 4 del punto):** con ningún celular conectado al AP y luego con uno:
```bash
curl -s http://127.0.0.1:8000/api/health | python3 -m json.tool | tee -a ~/evidencias/IT-15_health.log
```
**Guardar:** el registro de las dos consultas.
**Aprobada si:** `ap.clients` pasa de `0` a `1`. *Aprobada el 5-dic a las 17:45 (resumen de campo de la Pi).*

---

## 6. Producto: arranque, puesta en marcha (bring-up), restablecimiento de fábrica (factory reset) y sensado

> Primero hay que **implementar** estas funciones. Los pasos se ajustan cuando estén definidas.

### IT-10 — Arranque automático del centro con systemd 🎥

> **Pendiente.** Hoy existen `cpcd.service` y `wisun-borderrouter` (con su ajuste `wilink.conf`), pero **no se encienden solos** al prender el PC y **no existe** un servicio para `centro.py`. Antes de esta prueba hay que crear `centro.service` y activarlos con `sudo systemctl enable cpcd wisun-borderrouter centro`.

**Pasos:**
1. Reiniciar el PC del centro con el kit conectado. Cronometrar hasta que el panel responda.
2. Revisar los servicios:
   ```bash
   { date; systemctl status cpcd wisun-borderrouter centro --no-pager; journalctl -b -u cpcd -u wisun-borderrouter -u centro --no-pager | head -200; } 2>&1 | tee ~/evidencias/IT-10_arranque.log
   ```
3. Matar un servicio y ver que vuelve: `sudo kill -9 $(pidof wsbrd)`, esperar 10 s y repetir `systemctl status wisun-borderrouter`.

**Guardar:** el registro y el tiempo de arranque.
**Aprobada si:** todo sube solo, en orden (cpcd → wsbrd → centro), y el servicio que se mató se reinicia.

### BU-01 — Puesta en marcha siguiendo el manual 🎥

**Objetivo:** demostrar que una persona no experta deja el centro funcionando con el manual.

**Pasos:**
1. Partir de un centro en estado de fábrica (después de FR-01).
2. **Un integrante que no implementó la puesta en marcha** sigue `INSTALACION.md` (sección 5) **sin ayuda**. Otro integrante solo observa y anota.
3. Anotar cada paso: tiempo, dudas y errores del manual.

**Guardar:** la hoja de observación (pasos, tiempo total, dudas), los registros que produzca (por ejemplo UT-SBC-03) y capturas del resultado (panel funcionando).
**Aprobada si:** el centro queda funcionando sin ayuda. Las dudas se usan para corregir el manual.

### FR-01 — Restablecimiento de fábrica 🎥

**Pasos:**
1. **Antes:** guardar el estado (reportes, vinculación con el radio y estado de la red):
   ```bash
   { date; ls -l $WILINK/Codigo/Centro_PC/reportes.db; sudo ls -l /root/.cpcd/ /var/lib/wsbrd/; } 2>&1 | tee ~/evidencias/FR-01_antes.log
   ```
2. Ejecutar el restablecimiento (botón o comando, según se implemente).
3. **Después:** repetir el mismo comando y guardarlo en `FR-01_despues.log`.

**Guardar:** los dos registros y el video del procedimiento (por ejemplo, mantener presionado el botón).
**Aprobada si:** todo lo configurado en la puesta en marcha quedó borrado y el equipo pide la puesta en marcha de nuevo.

### FR-02 — Puesta en marcha después del restablecimiento

Repetir BU-01 justo después de FR-01. **Guardar** lo mismo que en BU-01.

### FR-03 — Protección contra un restablecimiento accidental

**Pasos:** pulsar el botón brevemente (o ejecutar el comando sin confirmar) y repetir el comando de `FR-01_antes.log`.
**Aprobada si:** no se borra nada. **Guardar:** el registro repetido (`FR-03_despues.log`).

### SE-01 — Sensado o actuación

**Pasos (generales, se ajustan a la variable elegida):**
1. Medir la variable con el sistema y, al mismo tiempo, con un instrumento de referencia (multímetro, termómetro, luxómetro del celular…) en al menos 5 puntos del rango.
2. Si es un actuador: provocar el evento (por ejemplo, un reporte crítico) y comprobar que actúa.

**Guardar:** `SE-01_mediciones.csv` (valor del sistema, valor de referencia, error), una foto del montaje y un video si es un actuador.
**Aprobada si:** el error está dentro de la tolerancia que se defina, o el actuador responde siempre.

---

## 7. Instrumentación por software (IS)

### IS-01 — Memoria y procesador

**Pasos:**
1. En reposo, durante 1 minuto:
   ```bash
   top -b -d 1 -n 60 -p $(pidof cpcd),$(pidof wsbrd),$(pgrep -d, -f "python3 centro.py") > ~/evidencias/IS-01_top_reposo.log
   ```
   `pgrep -d,` separa los números de proceso con comas, para que `top` funcione aunque `centro.py` aparezca dos veces.
2. Repetir mientras `probar.py` envía reportes una y otra vez (`IS-01_top_carga.log`).
3. Memoria ocupada:
   ```bash
   for p in cpcd wsbrd; do echo $p; grep -E 'VmRSS|VmPeak' /proc/$(pidof $p)/status; done | tee ~/evidencias/IS-01_memoria.log
   free -h | tee -a ~/evidencias/IS-01_memoria.log
   ```

**Guardar:** los tres registros y una tabla con el uso de procesador y de memoria (promedio y máximo) de cada programa.
**Aprobada si:** se obtienen los valores y la memoria no crece sin parar.

### IS-02 — Uso del canal y puertos

**Pasos:**
1. Contadores antes:
   ```bash
   { date; ip -s link show tun0; } 2>&1 | tee ~/evidencias/IS-02_antes.log
   ```
2. Enviar N reportes conocidos (por ejemplo, 20).
3. Contadores después (`IS-02_despues.log`). La diferencia de bytes recibidos (RX) y enviados (TX), dividida entre N, da los bytes por reporte.
4. Puertos en uso:
   ```bash
   sudo ss -tulpn | tee ~/evidencias/IS-02_puertos.log
   ```

**Guardar:** los tres registros y el cálculo de bytes por reporte.
**Aprobada si:** se ve el UDP 1234 (receptor de `centro.py`) y el TCP 8080 (panel), y los contadores cuadran con los reportes enviados.

### IS-03 — Acceso a los puertos serie (kit en el PC y UART3 en la Pi 4 del punto)

**Pasos en el PC del centro:**
```bash
sudo timeout 30 strace -f -tt -e trace=openat,read,write -p $(pidof cpcd) -o ~/evidencias/IS-03_strace_cpcd.log
```
Durante esos 30 s, enviar un reporte.
También se puede ver qué programa tiene abierto el puerto del kit (por la ruta fija, porque el kit a veces aparece como `ttyACM1`):
```bash
sudo lsof $(readlink -f /dev/serial/by-id/usb-Silicon_Labs_J-Link_Pro_OB_border_router_000440331480-if00) 2>&1 | tee ~/evidencias/IS-03_lsof.log
```

**Pasos en la Pi 4 del punto:** lo mismo con `gt-mesh` y `/dev/ttyAMA3`:
```bash
sudo timeout 30 strace -f -tt -e trace=openat,read,write -p $(pgrep -f mesh.py) -o ~/evidencias/IS-03_strace_gt-mesh.log
```

**Guardar:** los registros.
**Aprobada si:** se ven las lecturas y escrituras sobre el puerto serie cuando pasa un reporte.

### IS-04 — Fugas de memoria (valgrind)

**Pasos:** apagar los servicios (y cerrar el panel y `wisun_nodos.py`, ver [0.5](#05-la-red-del-centro-corre-como-servicio-systemd)), correr cpcd bajo valgrind unos 5 minutos y, en otra terminal, arrancar `sudo wsbrd -F /etc/wsbrd.conf` para que haya tráfico:
```bash
sudo systemctl stop wisun-borderrouter cpcd
sudo valgrind --leak-check=full --log-file=$HOME/evidencias/IS-04_valgrind_cpcd.log cpcd --conf /usr/local/etc/cpcd.conf
```
Terminar primero wsbrd y luego cpcd con `Ctrl+C`, y volver a los servicios con `sudo systemctl start wisun-borderrouter`. Bajo valgrind el programa va más lento; si el radio pierde el enlace, anotarlo como observación.

**Guardar:** el registro de valgrind (el resumen de fugas, sección `LEAK SUMMARY`).
**Aprobada si:** la memoria perdida con certeza (`definitely lost`) es 0 bytes o se explica.

---

## 8. Robustez y seguridad (RB y SG)

| ID | Qué hacer | Qué guardar | Aprobada si |
|---|---|---|---|
| RB-01 | Con 3 reportes en cola en el punto (sin confirmar), detener `centro.py` (o desconectar el kit); esperar 2 min y volver a arrancarlo | Registro de `centro.py`, `ver.py` después y `journalctl -u gt-mesh` en la Pi 4 | Llegan los 3, sin duplicados |
| RB-02 | Quitar y volver a dar alimentación al radio del punto; enviar un reporte desde el portal | `journalctl -u gt-mesh` en la Pi 4 y registro del centro | `gt-mesh` vuelve a abrir el socket y el reporte llega |
| RB-03 | Enviar un reporte con un detalle de 120 caracteres | Registro del centro y captura del panel | Se corta, pero el centro no falla |
| RB-04 | Enviar mensajes mal formados (`LANUBIA\|abc`, vacío, binario) con `nc` | Registro del centro | Responde `ERR` o los guarda como "otros mensajes", sin caerse |
| RB-05 | Ráfaga de 20 reportes en 1 minuto | Registro del centro y `ver.py` | Llegan los 20, sin avisos falsos de turnos faltantes |
| RB-06 | 1 hora con un reporte por minuto desde el punto | Registro del centro e IS-01 al principio y al final | 60 de 60 y memoria estable |

### SG-01 — Firewall de la Wi-Fi abierta

**Pasos:**
1. En la Pi 4 del punto, revisar que el firewall carga antes que el AP:
   ```bash
   { date; systemctl is-enabled gt-firewall gt-ap-boot hostapd; systemctl show -p Before gt-firewall; journalctl -b -u gt-firewall -u hostapd -o short-precise | head -20; } 2>&1 | tee ~/evidencias/SG-01_orden.log
   ```
2. Desde un portátil conectado a `RED-EMERGENCIA-GT01`:
   ```bash
   for p in 22 111 80; do nc -zv -w 3 192.168.50.1 $p; done 2>&1 | tee ~/evidencias/SG-01_puertos.log
   ```

**Guardar:** los dos registros.
**Aprobada si:** `gt-firewall` arranca antes que `hostapd`, y desde el AP el 22 y el 111 no responden y el 80 sí. *Aprobada el 5-dic desde un iPhone (tarea 5 del resumen de campo de la Pi).*

### SG-02 — Límite de reportes por celular

> Crea reportes **reales** que llegan al centro: usar una descripción que los identifique como prueba.

**Pasos:** desde un portátil conectado al AP, enviar 7 reportes seguidos; después, uno desde otro celular.
```bash
for i in 1 2 3 4 5 6 7; do curl -s -o /dev/null -w "%{http_code}\n" -H "Content-Type: application/json" \
  -d '{"org":"policia","situacion":"robo","descripcion":"Prueba SG-02","sector":"Prueba","reporter_name":"Prueba"}' \
  http://192.168.50.1/api/reports; done | tee ~/evidencias/SG-02_limite.log
```
**Guardar:** el registro y la captura del celular que envía después.
**Aprobada si:** los 5 primeros reciben `201`, los siguientes `429`, y el otro celular sí puede enviar. *Aprobada el 5-dic (tarea 3 del resumen de campo de la Pi).*

### SG-03 — Intentos de inicio de sesión

**Pasos:** desde un portátil conectado al AP, 6 intentos con una contraseña incorrecta; después, la correcta desde otro equipo, en el panel de la Pi.
```bash
for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w "%{http_code}\n" -H "Content-Type: application/json" \
  -d '{"username":"bomberos","password":"incorrecta"}' http://192.168.50.1/api/auth/login; done | tee ~/evidencias/SG-03_login.log
```
El vencimiento de las sesiones a las 12 h lo cubre `test_main.py` (UT-PA-03).
**Guardar:** el registro y la captura del ingreso desde el otro equipo.
**Aprobada si:** 5 respuestas `401` y luego `429`, y la contraseña correcta entra desde el otro equipo. *Aprobada el 5-dic (tarea 4 del resumen de campo de la Pi).*

### SG-04 — Privacidad de la API sin iniciar sesión

**Objetivo:** comprobar que, sin iniciar sesión, la API solo muestra el estado de entrega de un reporte, y que cada organismo solo ve sus reportes y sus estadísticas. Usa `pruebas/probar_organismos.py`, que **crea reportes**: correrlo solo contra un backend **aislado** con base temporal, nunca contra el real.

**Pasos (en el PC, con el entorno de UT-PA-03):**
1. Terminal A, backend aislado con contraseñas de prueba:
   ```bash
   mkdir -p /tmp/sg04 && cd $WILINK/Codigo/Punto_Acceso_RPi4/raiz/opt/gt/app && GT_DB_PATH=/tmp/sg04/gt.db GT_MESH_STATUS_PATH=/tmp/sg04/mesh.json \
     GT_ADMIN_PASSWORD=prueba-admin GT_BOMBEROS_PASSWORD=prueba-bomberos GT_SALUD_PASSWORD=prueba-salud GT_POLICIA_PASSWORD=prueba-policia \
     /tmp/venv-gt/bin/python -m uvicorn main:app --host 127.0.0.1 --port 18000
   ```
2. Terminal B, con esas mismas contraseñas en un archivo:
   ```bash
   echo '{"admin":"prueba-admin","bomberos":"prueba-bomberos","salud":"prueba-salud","policia":"prueba-policia"}' > /tmp/sg04/claves.json
   cd $WILINK/Codigo/Punto_Acceso_RPi4 && GT_PRUEBA_URL=http://127.0.0.1:18000 GT_PRUEBA_CLAVES=/tmp/sg04/claves.json python3 pruebas/probar_organismos.py 2>&1 | tee ~/evidencias/SG-04_probar_organismos.log
   ```

**Guardar:** el registro.
**Aprobada si:** 24/24 OK. *6-dic, contra el código del repositorio: 21/24; fallan las 3 comprobaciones del defecto 37 (lista pública, reporte por id sin sesión y estadísticas por organismo).*

---

## 9. Mediciones (ME)

### ME-01 — Señal y pérdida según la distancia

**Pasos:**
1. Centro fijo. Llevar el repetidor (con batería) a 5, 10, 25, 50, 100 m… en línea recta y anotar si hay línea de vista.
2. En el PC, dejar corriendo la medición; en cada distancia, escribir los metros y Enter (queda marcado en el archivo):
   ```bash
   sudo python3 $WILINK/Codigo/Scripts/medir_alcance.py fd12:3456::4e97:a1ff:fe68:d0df
   ```
   El programa guarda el ping y la intensidad de señal (RSSI) en `Codigo/Scripts/mediciones/` (esa carpeta no se sube al repositorio).
3. Seguir hasta que el nodo se pierda. Terminar con `Ctrl+C` (muestra un resumen por cada distancia).

**Guardar:** `ME-01_rssi_distancia.csv` con las columnas `distancia_m, linea_de_vista, rssi_dbm, perdida_pct, latencia_prom_ms`, una foto de cada ubicación y la ubicación aproximada (mapa o GPS del celular).

### ME-02 — Latencia según el número de saltos

Usar los resultados de IT-02 (1 salto) y de IT-05 (2 saltos), con `ping -c 100` cada uno. **Guardar:** `ME-02_latencia.csv`.

### ME-03 — Tiempo de unión y de recuperación

Usar los tiempos de IT-01 (3 repeticiones) y de IT-05 (3 repeticiones). **Guardar:** `ME-03_tiempos.csv` con el promedio y el máximo.

### ME-04 — Capacidad

Ráfagas de 10, 20, 40 y 80 reportes por minuto. **Guardar:** `ME-04_capacidad.csv` (enviados, recibidos, % de pérdida). La capacidad es la mayor tasa sin pérdidas.

### ME-05 — Facilidad de uso

Una persona ajena al proyecto se conecta a `RED-EMERGENCIA-GT01` y envía un reporte desde su celular, sin explicaciones. **Guardar:** tiempo, si lo logró y sus comentarios (sin datos personales). **Aprobada si** lo logra sola.

---

## 10. Carcasa (CA)

### CA-01 — Inspección de la carcasa

**Pasos:**
1. Montar los equipos en la carcasa (Pi 4 + módulo del punto; si aplica, el kit del centro y los repetidores).
2. Revisar con una lista: los equipos quedan fijos, la antena sale o no queda tapada por metal, los conectores (USB, alimentación, UART) se alcanzan sin desarmar, los LED o la pantalla se ven y hay ventilación.
3. Con la Pi 4 del punto cerrada en la caja, 30 minutos funcionando:
   ```bash
   for i in $(seq 1 30); do date +%T; vcgencmd measure_temp; sleep 60; done | tee ~/evidencias/CA-01_temperatura.log
   ```

**Guardar:** la lista revisada, fotos de la carcasa (abierta, cerrada y con los conectores) y `CA-01_temperatura.log`.
**Aprobada si:** se cumple toda la lista y la Pi 4 no pasa de unos 80 °C (temperatura a la que empieza a bajar su velocidad).

### CA-02 — La red funciona con la caja cerrada

**Pasos:** desde el PC del centro, `ping -c 50 -W 10` al radio del punto con la caja abierta y luego cerrada, sin mover los equipos. Anotar la intensidad de señal (RSSI) del registro de wsbrd o de `wisun_nodos.py` en los dos casos.
**Guardar:** `CA-02_abierta.log`, `CA-02_cerrada.log` y los dos valores de RSSI.
**Aprobada si:** la pérdida y la señal son parecidas (diferencia de pocos dB).

---

## 11. Entrega de la evidencia

1. Copiar la carpeta `~/evidencias` del PC del centro (y la de la Pi 4 del punto) a `Proyecto_3_WiLink/Documentos/Resultados_Pruebas/` del repositorio, por USB o con `scp`.
2. Revisar que ningún archivo tenga claves (`binding.key`, llaves privadas, contraseñas, PIN).
3. Pasar cada ficha al [Documento 2](02_Matriz_verificacion_y_plan_de_pruebas.md): actualizar *Estado* y *Responsables* en la matriz (sección 2), y agregar los resultados con su evidencia en la sección 4.
4. Las fotos van a `Imagenes/`; los videos, a la carpeta del video final (no al repositorio).
