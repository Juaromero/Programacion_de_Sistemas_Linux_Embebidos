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

No subir `binding.key`, llaves privadas ni contraseñas. Los certificados de `wsbrd.conf` son los de ejemplo de Silicon Labs.
