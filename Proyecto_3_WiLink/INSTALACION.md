# Instalación, configuración y uso — Proyecto 3: WiLink

Este documento es el **manual de usuario** del sistema: montaje, grabación de los radios, instalación del software, **bring-up**, uso diario, **factory reset** y solución de problemas.

**Contenido:** [1. Hardware](#1-hardware-y-conexiones) · [2. Firmware](#2-firmware-de-los-radios) · [3. Centro](#3-software-del-centro-raspberry-pi-5) · [4. Punto de acceso](#4-punto-de-acceso-raspberry-pi-4) · [5. Bring-up](#5-bring-up-configuración-inicial) · [6. Uso](#6-uso-diario) · [7. Factory reset](#7-factory-reset) · [8. Referencia](#8-referencia-de-comandos) · [9. Problemas](#9-solución-de-problemas)

---

## 1. Hardware y conexiones

| Equipo | Papel |
|---|---|
| Raspberry Pi 5 (8 GB) + HAT *Wi SUN-EVB-V1.0* con antena en el u.FL | Centro de recepción |
| Raspberry Pi 4 (2 GB) + módulo Silent Smart | Punto de acceso |
| Módulo Silent Smart con batería | Repetidor |
| Wireless Pro Kit BRD4002A | Solo para grabar los radios |

Conexiones detalladas en el [Documento 1, sección 1.4](Documentos/01_Especificacion_tecnica_y_arquitectura.md#14-conexiones). Resumen:

- **HAT ↔ Pi 5:** UART4, GPIO12 (TX de la Pi) → PB01 y GPIO13 (RX de la Pi) ← PB00. Sin RTS/CTS.
- **Módulo ↔ Pi 4:** PA08 → pin 29, PA09 ← pin 7, 3V6 → pin 1, IOVDD → pin 17, GND → pin 6. **Nunca 5 V.**

> **Siempre conectar la antena de la HAT antes de encender.** Sin antena la señal cae de unos -50 dBm a -90/-100 dBm.

---

## 2. Firmware de los radios

1. Cerrar cualquier `commander rtt connect` abierto (bloquea el J-Link).
2. Conectar el SWD al BRD4002A: GND, DIO → F0, CLK → F1, NRST → F4. En los módulos sueltos, además VDD → VRF.
3. **Revisar el ID** y comparar los últimos 4 caracteres (`ca11` es el centro):
   ```bash
   commander device info --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56
   ```
4. Grabar y verificar:
   ```bash
   commander flash  <archivo>.s37 --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56
   commander verify <archivo>.s37 --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56
   ```

| Radio | Imagen |
|---|---|
| HAT del centro | `centro_rcp_hat.s37` |
| Punto y repetidores | `nodo_soc_socket_uart.s37` |

Si el RCP cambia de firmware, hay que **volver a vincular** `cpcd` (sección 5).

> Pendiente: subir las imágenes `.s37` y los proyectos a [`Codigo/Firmware_EFR32FG25/`](Codigo/Firmware_EFR32FG25/).

---

## 3. Software del centro (Raspberry Pi 5)

### 3.1 Dependencias

`wsbrd` (wisun-br-linux 2.10.3) y `cpcd` (cpc_daemon 4.9.1, con mbedTLS 3.6.x) se compilan desde sus fuentes e instalan en `/usr/local` (`sudo ninja -C build install`). El software del centro solo usa la biblioteca estándar de Python 3.

### 3.2 UART de la HAT

En `/boot/firmware/config.txt`, sección `[all]`:

```
dtoverlay=uart4-pi5     # /dev/ttyAMA4 en GPIO12 (TX) / GPIO13 (RX) → HAT
```

### 3.3 cpcd — `/usr/local/etc/cpcd-hat.conf`

Copia del `cpcd.conf` de fábrica con estos cambios:

```
uart_device_file: /dev/ttyAMA4
uart_device_baud: 115200
uart_hardflow: false
binding_key_file: /root/.cpcd/binding.key
```

### 3.4 wsbrd — `/etc/wsbrd.conf`

```
cpc_instance = cpcd_0
ipv6_prefix = fd12:3456::/64
network_name = Wi-SUN\x20Network
domain = NA
chan_plan_id = 1
phy_mode_id = 0x02
key = /usr/local/share/doc/wsbrd/examples/br_key.pem
certificate = /usr/local/share/doc/wsbrd/examples/br_cert.pem
authority = /usr/local/share/doc/wsbrd/examples/ca_cert.pem
trace = 15.4,icmp,dhcp,rpl,mpl,drop
rcp_trace = mac
```

### 3.5 Programa del centro

```bash
mkdir -p ~/centro
# copiar el contenido de Codigo/Centro_RPi5/ en ~/centro/
```

> Pendiente: script de instalación y servicios `systemd` (cpcd → wsbrd → centro.py).

---

## 4. Punto de acceso (Raspberry Pi 4)

- `dtoverlay=uart3` en `config.txt` → `/dev/ttyAMA3`.
- El portal cautivo `EMERGENCIA-LA-ENEA` (192.168.4.1) y la cola de reportes los desarrolló el equipo del punto. *Pendiente:* subirlos a [`Codigo/Punto_Acceso_RPi4/`](Codigo/Punto_Acceso_RPi4/).
- El punto **no** lleva `wsbrd` ni `cpcd`.

---

## 5. Bring-up (configuración inicial)

> **Pendiente de definir e implementar.** Lo que hoy se hace a mano en un equipo nuevo:

1. Crear el directorio de la clave: `sudo mkdir -p /root/.cpcd`.
2. Vincular la Pi con su radio:
   ```bash
   sudo cpcd --conf /usr/local/etc/cpcd-hat.conf --bind ecdh
   ```
   Esperar `Binding successful`.
3. Primer arranque de `wsbrd` con el almacenamiento limpio: `sudo wsbrd -F /etc/wsbrd.conf -D`.
4. Crear el Wi-Fi propio del centro:
   ```bash
   sudo nmcli connection add type wifi ifname wlan0 con-name bomberos-ap autoconnect no ssid BOMBEROS-CENTRO \
     802-11-wireless.mode ap 802-11-wireless.band bg 802-11-wireless.channel 6 \
     ipv4.method shared ipv4.addresses 10.42.0.1/24 ipv6.method disabled \
     wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp \
     wifi-sec.pmf disable wifi-sec.psk '<clave de 8 o más caracteres>'
   sudo nmcli connection modify bomberos-ap connection.autoconnect yes connection.autoconnect-priority 10
   ```
5. Definir el PIN del panel (`--pin`).

---

## 6. Uso diario

### 6.1 Encender la red y el centro

1. Prender la Pi 5 (HAT con antena) y esperar 1 minuto.
2. Desde un computador, conectarse al Wi-Fi **`BOMBEROS-CENTRO`** y entrar por `ssh` a `10.42.0.1`.
3. **Terminal 1:** `sudo cpcd --conf /usr/local/etc/cpcd-hat.conf` → esperar `Daemon startup was successful`.
4. **Terminal 2:** `sudo wsbrd -F /etc/wsbrd.conf` → esperar `Wi-SUN Border Router is ready`.
5. Prender el repetidor y el punto de acceso. **Esperar de 2 a 5 minutos.**
6. Revisar los radios: `sudo python3 ~/wisun_nodos.py`.
7. **Terminal 3:** `cd ~/centro && sudo python3 centro.py`.
8. En el navegador: `http://10.42.0.1:8080` → "en línea" → activar el sonido.
9. Probar con un reporte desde el portal `EMERGENCIA-LA-ENEA`.

### 6.2 Panel de Bomberos

- **Contadores:** críticas activas, activas en total, sin atender por más de 5 min, personas a salvo.
- **Pestañas:** Emergencias (Verificar → Despachar → En sitio → Atendido, o Descartar), Personas a salvo (con buscador), Estado de la red, Historial y Mensajes libres.
- **Alertas:** fila roja si un reporte lleva más de 5 minutos sin atender; parpadeo y pitido con los críticos nuevos; aviso de turnos faltantes.

### 6.3 Apagar

`Ctrl+C` en este orden: centro → wsbrd → cpcd. Luego `sudo shutdown -h now`.

### 6.4 Reglas

- **No reiniciar `wsbrd` seguido:** cada reinicio obliga a todos los radios a volver a entrar.
- Para actualizar el centro, reiniciar solo `centro.py`.
- Un solo `centro.py` a la vez.
- La red Wi-SUN solo existe dentro de la Pi 5 (`tun0`).

---

## 7. Factory reset

> **Pendiente de definir e implementar.** Debe devolver el equipo al estado de la sección 5 (bring-up). Elementos candidatos: base de datos `reportes.db`, almacenamiento de `wsbrd` (`-D`), clave de vinculación de `cpcd`, conexión `bomberos-ap` y PIN del panel.

---

## 8. Referencia de comandos

| Comando | Dónde | Qué hace |
|---|---|---|
| `sudo python3 ~/wisun_nodos.py [--todos] [--sin-ping]` | Pi 5 | Radios conectados, padre, saltos, señal e IPv6 |
| `python3 ver.py` | Pi 5, `~/centro` | Ver lo guardado desde la terminal |
| `python3 probar.py` | Pi 5, `~/centro` | Simula un punto de acceso (11 mensajes) |
| `wisun get wisun` | Consola del radio | Estado de unión |
| `wisun udp_client` / `socket_write` / `socket_read` | Consola del radio | Enviar y leer UDP |
| `GET /api/estado`, `/api/historial`, `/api/red`; `POST /api/reportes/<n>/estado` | Panel | API del centro |

---

## 9. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| cpcd: `secondary seems unresponsive` | UART equivocada o firmware con otros pines | Usar `/dev/ttyAMA4` y `centro_rcp_hat.s37` |
| cpcd: `Failed to open key file` | No existe `/root/.cpcd` | `sudo mkdir -p /root/.cpcd` |
| La clave de vinculación no coincide | El radio tiene otra clave | Borrado total del radio y `--bind ecdh` |
| `RPL storage out-of-date` | Almacenamiento viejo de `wsbrd` | `wsbrd -D` una vez |
| `neighbor not found` tras reiniciar | Los radios aún no han vuelto a entrar | Esperar de 2 a 5 minutos |
| `Address already in use` | Otro `centro.py` corriendo | `sudo pkill -f centro.py` |
| El punto deja reportes en PENDIENTE | Su radio se está reautenticando | Esperar su `rpl-dao`; si sigue, revisar el socket |
| Mensajes cortados | La consola del Socket admite 127 caracteres | Mensajes más cortos |
| `ping fd12:…` desde el PC: red inaccesible | La red solo existe en la Pi 5 | Hacer el ping desde la Pi 5 |
