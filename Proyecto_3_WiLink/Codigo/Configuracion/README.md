# Configuración del PC del centro

| Archivo | Va instalado en |
|---|---|
| `cpcd.conf` | `/usr/local/etc/cpcd.conf` |
| `wsbrd.conf` | `/etc/wsbrd.conf` |
| `cpcd.service` | `/etc/systemd/system/cpcd.service` |
| `wisun-borderrouter.service.d/wilink.conf` | `/etc/systemd/system/wisun-borderrouter.service.d/wilink.conf` |

`cpcd.conf` y `cpcd.service` usan la ruta fija del kit (`/dev/serial/by-id/usb-Silicon_Labs_J-Link_Pro_OB_…-if00`): en otro kit hay que cambiar el número de serie (ver `ls /dev/serial/by-id/`).

El servicio `wisun-borderrouter.service` viene instalado con wsbrd; `wilink.conf` solo le agrega la dependencia de `cpcd` (si cpcd cae, wsbrd también) y una espera de 5 s entre reintentos. `cpcd.service` está atado al dispositivo USB del kit (`BindsTo=`): si se desconecta, cpcd se detiene limpio.

## Instalar (una sola vez, desde esta carpeta)

```bash
sudo cp cpcd.conf /usr/local/etc/cpcd.conf
sudo cp wsbrd.conf /etc/wsbrd.conf
sudo cp cpcd.service /etc/systemd/system/
sudo mkdir -p /etc/systemd/system/wisun-borderrouter.service.d
sudo cp wisun-borderrouter.service.d/wilink.conf /etc/systemd/system/wisun-borderrouter.service.d/
sudo systemctl daemon-reload
```

## Uso diario

```bash
sudo systemctl start wisun-borderrouter       # arranca cpcd y luego wsbrd
systemctl status wisun-borderrouter cpcd
journalctl -u cpcd -u wisun-borderrouter -f
sudo systemctl stop wisun-borderrouter cpcd
```

No se habilitan al encender el PC (sin `enable`), porque el kit no siempre está conectado. `centro.py` todavía se arranca a mano.

## Nombre de la red: `WILINK`

Desde el 7-dic-2026 la red se llama **`WILINK`** (antes, el nombre de ejemplo `Wi-SUN Network`). Cerca del laboratorio hay otra red Wi-SUN con la configuración de ejemplo: mismo nombre y mismos certificados. Por eso los radios se unían a ella y los reportes no llegaban al centro (defecto 38 del Documento 2).

- **Todos los radios** deben tener el mismo nombre que `wsbrd.conf`. En la consola de cada radio:

  ```text
  wisun set wisun.network_name WILINK
  wisun save
  wisun disconnect
  wisun join_fan11
  ```

  `wisun reset` **no** reinicia el radio: borra sus ajustes y vuelve al nombre de ejemplo.
- `nodo_socket.s37` (8-dic) ya trae el nombre `WILINK`. Un radio con la imagen anterior trae el nombre de ejemplo: hay que ponerle `WILINK` antes de usarlo.
- Para saber a qué red está unido un radio: `wisun get wisun.ip_address_border_router` debe dar la dirección del centro (`fd12:3456::b635:22ff:fe98:2361`).
- **Al cambiar el nombre en el centro**, wsbrd no arranca y muestra `Network Name out-of-date in storage`. Hay que apartar su almacenamiento: con el servicio detenido, mover `/var/lib/wsbrd` a otra carpeta y crearla vacía con dueño `wisun:wisun`. La PAN cambia de identificador y todos los radios se vuelven a unir.

No subir `binding.key`, llaves privadas ni contraseñas. Los certificados de `wsbrd.conf` son los de ejemplo de Silicon Labs.
