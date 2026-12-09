# Instalación, configuración y uso — Proyecto 3: WiLink

Este documento es el **manual de usuario** del sistema: montaje, programación de los radios, instalación del software, **bring-up**, uso diario, **factory reset** y solución de problemas.

**Contenido:** [1. Hardware](#1-hardware-y-conexiones) · [2. Firmware](#2-firmware-de-los-radios) · [3. Centro](#3-software-del-centro-pc-con-linux) · [4. Punto de acceso](#4-punto-de-acceso-raspberry-pi-4) · [5. Bring-up](#5-bring-up-configuración-inicial) · [6. Uso](#6-uso-diario) · [7. Factory reset](#7-factory-reset) · [8. Referencia](#8-referencia-de-comandos) · [9. Problemas](#9-solución-de-problemas)

---

## 1. Hardware y conexiones

| Equipo | Papel |
|---|---|
| **Kit FG25-PK6011A**: mainboard BRD4002A + radio board BRD4270B, con antena | Border Router del centro (radio RCP) y programador de los módulos |
| **PC con Linux** | Host del Border Router: `cpcd`, `wsbrd` y `centro.py` |
| **Raspberry Pi 4 Model B** + módulo **WS8858FLS** | Punto de acceso |
| Módulo **WS8858FLS** con batería | Repetidor |

Conexiones detalladas en el [Documento 1, sección 1.4](Documentos/01_Especificacion_tecnica_y_arquitectura.md#14-conexiones). Resumen:

- **Kit ↔ PC:** un cable USB. Conectarlo en un puerto estable y **no conectar nada a los pines del kit** mientras la red funciona, porque una desconexión del USB tumba toda la red.
- **Módulo ↔ Raspberry Pi 4:** PA08 → pin 29, PA09 ← pin 7, 3V6 → pin 1, IOVDD → pin 17, GND → pin 6. **Nunca 5 V.** Sin RTS/CTS.

---

## 2. Firmware de los radios

| Radio | Imagen |
|---|---|
| Kit del centro (BRD4270B, ID …2361) | `wisun_rcp_centro.s37` |
| Punto y repetidores (WS8858FLS d0de, d0df, d117) | `nodo_socket.s37` |

Las imágenes están en [`Codigo/Firmware_EFR32FG25/imagenes/`](Codigo/Firmware_EFR32FG25/imagenes/); los comandos se ejecutan desde esa carpeta. Antes de programar, apagar la red: `sudo systemctl stop wisun-borderrouter cpcd`.

### 2.1 Programar el radio del kit

```bash
commander device info --serialno <serie-del-kit>      # comprobar que el ID termina en 2361
commander flash  wisun_rcp_centro.s37 --serialno <serie-del-kit>
commander verify wisun_rcp_centro.s37 --serialno <serie-del-kit>
```

Después de reprogramar el radio del kit hay que **repetir la vinculación** de `cpcd` (sección 5, paso 3).

### 2.2 Programar un módulo WS8858FLS con el mismo kit

El kit es a la vez Border Router y programador:

1. Apagar la red (se cae para todos): `sudo systemctl stop wisun-borderrouter cpcd`. Cerrar el panel y `wisun_nodos.py`, que pueden volver a arrancarla.
2. Desconectar el USB y **retirar la radio board BRD4270B**. Si se deja puesta, `commander` programa el radio del centro.
3. Cablear el módulo: VDD → VRF, GND → GND, DIO → F0, CLK → F1, NRST → F4.
4. Conectar el USB y **verificar el ID** (no debe terminar en 2361):
   ```bash
   commander device info --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56
   ```
5. Programar y verificar:
   ```bash
   commander flash  nodo_socket.s37 --masserase --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56
   commander verify nodo_socket.s37 --serialno <serie-del-kit> --device EFR32FG25A221F1920IM56
   ```
6. Desconectar, **volver a poner la BRD4270B**, conectar y arrancar la red: `sudo systemctl start wisun-borderrouter`.

![Kit BRD4002A cableado como programador del módulo WS8858FLS](Imagenes/Conexion_flasheo_WS8858.jpg)

*Conexión del kit BRD4002A con el módulo WS8858FLS para programarlo (paso 3).*

> Cerrar cualquier `commander rtt connect` antes de programar: bloquea el J-Link y puede dejar el chip a medio grabar (se recupera con `commander device recover`).

> Imágenes `.s37` (con `SHA256SUMS`) y proyectos de Simplicity Studio en [`Codigo/Firmware_EFR32FG25/`](Codigo/Firmware_EFR32FG25/).

---

## 3. Software del centro (PC con Linux)

### 3.1 Dependencias

`wsbrd` (wisun-br-linux 2.10.3) y `cpcd` (cpc_daemon 4.9.1, con mbedTLS 3.6.x) se compilan desde sus fuentes e instalan en `/usr/local` (`sudo ninja -C build install`). El software del centro solo usa la biblioteca estándar de Python 3.

`wsbrd` baja sus privilegios al usuario `wisun`. Hay que crear el usuario y su carpeta de estado:

```bash
sudo useradd -r -s /usr/sbin/nologin wisun
sudo mkdir -p /var/lib/wsbrd && sudo chown wisun:wisun /var/lib/wsbrd
```

### 3.2 cpcd — `/usr/local/etc/cpcd.conf`

```yaml
instance_name: cpcd_0
bus_type: UART
uart_device_file: /dev/serial/by-id/usb-Silicon_Labs_J-Link_Pro_OB_<…>-if00
uart_device_baud: 921600
uart_hardflow: true
disable_encryption: false
binding_key_file: ~/.cpcd/binding.key     # ~ = /root, porque corre como root
```

Se usa la ruta `/dev/serial/by-id/…` en vez de `/dev/ttyACM0` porque al reconectar el kit a veces aparece como `ttyACM1`. Para ver la ruta: `ls /dev/serial/by-id/`.

### 3.3 wsbrd — `/etc/wsbrd.conf`

```ini
cpc_instance = cpcd_0
ipv6_prefix = fd12:3456::/64
user = wisun
group = wisun
network_name = WILINK
domain = NA
chan_plan_id = 1
phy_mode_id = 0x02
key = /usr/local/share/doc/wsbrd/examples/br_key.pem
certificate = /usr/local/share/doc/wsbrd/examples/br_cert.pem
authority = /usr/local/share/doc/wsbrd/examples/ca_cert.pem
trace = 15.4,icmp,dhcp,rpl,mpl,drop
rcp_trace = mac
```

> Los certificados son los de ejemplo de Silicon Labs: sirven para el laboratorio, no para un despliegue real.

> **Nombre de la red:** `WILINK`, igual en el centro y en **todos** los radios (`nodo_socket.s37` del 8-dic ya lo trae; en un radio con otro nombre: `wisun set wisun.network_name WILINK` + `wisun save` en su consola). Con el nombre de ejemplo `Wi-SUN Network` los radios se unían a otra red cercana. Detalles en [`Codigo/Configuracion/`](Codigo/Configuracion/README.md#nombre-de-la-red-wilink).

### 3.4 Programa del centro

El programa del centro se corre directamente desde la carpeta [`Codigo/Centro_PC/`](Codigo/Centro_PC/) del repositorio clonado en el PC (ahí se crea `reportes.db`, que no se sube). No necesita `sudo`.

> Servicios `systemd` de `cpcd` y `wsbrd`: ver [`Codigo/Configuracion/`](Codigo/Configuracion/) (`sudo systemctl start wisun-borderrouter` arranca cpcd y luego wsbrd). Pendiente: servicio para `centro.py` y script de instalación.

---

## 4. Punto de acceso (Raspberry Pi 4)

Punto **GT01 «LaNubia»**. Código, configuración y pasos de instalación en [`Codigo/Punto_Acceso_RPi4/`](Codigo/Punto_Acceso_RPi4/README.md).

| Pieza | Dónde | Qué hace |
|---|---|---|
| UART3 | `dtoverlay=uart3` en `/boot/firmware/config.txt` → `/dev/ttyAMA3` | Enlace con el radio d0de |
| Wi-Fi `RED-EMERGENCIA-GT01` | `hostapd` en `wlan0` (red 192.168.50.0/24) | Red abierta para los celulares |
| Portal web | `/var/www/gt/` (`app.js`, `sw.js`) | Formulario del ciudadano; funciona sin internet |
| `gt-backend` | `/opt/gt/app/main.py` | API del portal (`POST /api/reports`, `/api/stats`) y panel de la Pi |
| `gt-mesh` | `/opt/gt/app/mesh.py` | Toma los reportes de la cola, se los dicta al radio y espera el `OK` del centro (Documento 3, sección 6.2) |
| Base de datos | `/opt/gt/data/gt.db` | Cola y estado de los reportes (`payload`, `remote_id`, `confirmed_at`) |
| Configuración | `/etc/gt/gt.env` | Por ejemplo `GT_MESH_ACK_WAIT=40` |
| Herramientas | `/opt/gt/tools/mesh-selftest.sh`, `mesh_sim.py` | Autoprueba aislada con simulador del radio y del centro |

- El punto **no** lleva `wsbrd` ni `cpcd`: su radio funciona solo (SoC Socket).
- El punto envía los reportes a la IPv6 del centro (`CENTER_IP`): `fd12:3456::b635:22ff:fe98:2361`, puerto 1234.
- Para usar la consola del radio a mano hay que detener antes `gt-mesh` (`sudo systemctl stop gt-mesh`), porque ocupa la UART.
- La Pi no tiene RTC ni internet: al encenderla, su hora puede estar mal. Ponerla en hora con `sudo date -s "…"`, o darle NTP desde el PC del centro.

![Conexión Raspberry Pi 4 ↔ WS8858FLS por UART3](Imagenes/Conexion_RPi4_WS8858.jpg)

*Conexión Raspberry Pi 4 ↔ WS8858FLS por UART3: pines documentados y su correspondencia en el diagrama. El enlace usa TX, RX, 3V3 y GND; el firmware no usa RTS/CTS.*

---

## 5. Bring-up (configuración inicial)

> **Pendiente de definir e implementar.** Lo que hoy se hace a mano en un PC nuevo:

1. Instalar `cpcd` y `wsbrd`, y crear el usuario `wisun` y `/var/lib/wsbrd` (sección 3.1).
2. Escribir `/usr/local/etc/cpcd.conf` con la ruta `by-id` del kit y `/etc/wsbrd.conf` (secciones 3.2 y 3.3).
3. Vincular el PC con el radio del kit:
   ```bash
   sudo mkdir -p /root/.cpcd
   sudo cpcd --conf /usr/local/etc/cpcd.conf --bind ecdh
   ```
   Esperar `Binding successful`. Si el radio ya tenía otra clave, borrarlo por completo y volver a programar `wisun_rcp_centro.s37` antes de vincular.
4. Primer arranque de `wsbrd` con el almacenamiento limpio: `sudo wsbrd -F /etc/wsbrd.conf -D`.
5. Definir el PIN del panel (`--pin`).

---

## 6. Uso diario

### 6.1 Encender la red y el centro

Los comandos se escriben desde la carpeta `Proyecto_3_WiLink` del repositorio.

1. Conectar el kit (con antena) por USB al PC.
2. Arrancar la red: `sudo systemctl start wisun-borderrouter` (arranca `cpcd` y luego `wsbrd`). Seguir los mensajes con `journalctl -u cpcd -u wisun-borderrouter -f` hasta ver `Wi-SUN Border Router is ready`.
3. Comprobar: `ip -br addr show tun0` (debe mostrar `fd12:3456::b635:22ff:fe98:2361/64`).
4. Prender los repetidores y el punto de acceso. **Esperar de 2 a 5 minutos.**
5. Revisar los radios: `python3 Codigo/Scripts/wisun_nodos.py`.
6. **Otra terminal:** `cd Codigo/Centro_PC && python3 centro.py`.
7. En el navegador: `http://<ip-del-PC>:8080` → esperar "En vivo" → pulsar "Activar sonido".
8. Probar con un reporte desde el portal `RED-EMERGENCIA-GT01`.
9. Revisión rápida de todo: `bash Codigo/Scripts/revisar.sh`.

### 6.2 Panel de Bomberos

- **Emergencias sin ver:** los reportes nuevos, ordenados por prioridad, con el tiempo de espera de cada uno (ámbar a los 2 min y rojo a los 5 min). El botón **"Visto"** los pasa a **"Ya vistas"**.
- **Barra lateral:** personas a salvo (con buscador), radios en la red (solo los que responden al ping) y otros mensajes de radio (pruebas o reportes con error).
- **Alertas:** sonido con los reportes nuevos (hay que pulsar "Activar sonido" una vez) y aviso de turnos faltantes.
- El panel se actualiza solo, sin recargar la página. Si se arrancó con `--pin`, pide el PIN.

### 6.3 Apagar

`Ctrl+C` en la terminal de `centro.py` y luego `sudo systemctl stop wisun-borderrouter cpcd`.

### 6.4 Reglas

- **No reiniciar `wsbrd` seguido:** cada reinicio obliga a todos los radios a volver a entrar y sube la versión de la PAN.
- Para actualizar el centro, reiniciar solo `centro.py`.
- Un solo `centro.py` a la vez.
- La red Wi-SUN solo existe dentro del PC del centro (`tun0`).

---

## 7. Factory reset

> **Pendiente de definir e implementar.** Debe devolver el equipo al estado de la sección 5 (bring-up). Elementos candidatos: base de datos `reportes.db`, almacenamiento de `wsbrd` (`/var/lib/wsbrd`, o `-D`), clave de vinculación de `cpcd` (`/root/.cpcd/binding.key`), PIN del panel y configuración del punto de acceso.

---

## 8. Referencia de comandos

| Comando | Dónde | Qué hace |
|---|---|---|
| `ip -br addr show tun0` | PC del centro | Ver que la red está arriba |
| `ping fd12:3456::…` | PC del centro | Comprobar un radio |
| `sudo systemctl start wisun-borderrouter` / `sudo systemctl stop wisun-borderrouter cpcd` | PC del centro | Encender y apagar la red |
| `python3 wisun_nodos.py [--todos] [--sin-ping]` | PC del centro, `Codigo/Scripts` | Radios conectados, padre, saltos, señal e IPv6 |
| `bash revisar.sh` | PC del centro, `Codigo/Scripts` | Revisión rápida de la red, el receptor y el panel |
| `sudo python3 medir_alcance.py [ipv6]` | PC del centro, `Codigo/Scripts` | Pruebas de alcance |
| `python3 herramientas/ver.py` | PC del centro, `Codigo/Centro_PC` | Ver lo guardado desde la terminal |
| `python3 herramientas/probar.py` | PC del centro, `Codigo/Centro_PC` | Simula un punto de acceso (11 mensajes) |
| `wisun get wisun` | Consola del radio | Estado de unión |
| `wisun udp_client` / `socket_write` / `socket_read` | Consola del radio | Enviar y leer UDP |
| `echo hola \| nc -6 -u -w 10 <ipv6-del-radio> 1234` | PC del centro | Probar un radio con su servidor de eco UDP |
| `GET /api/estado`, `/api/red`, `/api/salud`, `/api/eventos`; `POST /api/reportes/<n>/estado` (`{"estado": "visto"}` o `"nuevo"`) | Panel | API del centro (con `--pin`, cabecera `X-PIN`) |

---

## 9. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `cpcd` termina con "I/O error" | El kit se desconectó del USB | Cambiar de puerto y no tocar los pines del kit. Revisar `journalctl -k \| grep "USB disconnect"`. Al reconectar, `sudo systemctl start wisun-borderrouter` |
| `cpcd` no conecta o falla la seguridad | La clave de vinculación del PC y la del radio son distintas | Repetir el binding (`--bind ecdh`). Si el radio se reprogramó, mover antes la clave vieja del PC |
| `cpcd`: `Failed to open key file` | No existe `/root/.cpcd` | `sudo mkdir -p /root/.cpcd` |
| `wsbrd`: `RPL storage out-of-date` | Estado guardado de una red anterior | Arrancar una vez con `wsbrd -D` |
| `wsbrd` no arranca por falta de `/var/lib/wsbrd` | Falta la carpeta de estado | Crearla con dueño `wisun:wisun` |
| El nodo nunca se une | Nombre, dominio, plan o PHY distintos, falta la antena, o la red se reinicia sin parar | Revisar la configuración del nodo y la estabilidad del USB |
| La ruta de un nodo cambia o se pierde por minutos | RPL buscando un padre nuevo (por ejemplo, se apagó un repetidor) | Es normal en una malla: esperar a que se recupere |
| Se programó el radio del centro por error | La BRD4270B seguía puesta | Volver a cargar `wisun_rcp_centro.s37` y repetir la vinculación (`--bind ecdh`) |
| `Address already in use` | Otro `centro.py` corriendo | `pkill -f centro.py` (con `sudo` si se arrancó con `sudo`) |
| El punto deja reportes sin confirmar | Su radio se está reautenticando o el enlace está débil | Esperar: `gt-mesh` reintenta solo. Si sigue, revisar `journalctl -u gt-mesh` en la Pi |
| Mensajes cortados | El radio tiene el firmware viejo (consola de 128 caracteres: 127 por comando) | Grabar `nodo_socket.s37` (consola de 256: 255 por comando) |
