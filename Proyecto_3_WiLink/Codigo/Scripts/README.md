# Scripts (PC del centro)

| Script | Qué hace | Uso |
|---|---|---|
| `wisun_nodos.py` | Lista los radios: nombre, ID, papel, autenticación, ruta al centro, saltos, señal, ping e IPv6 | `sudo python3 wisun_nodos.py [--todos] [--sin-ping]` |
| `revisar.sh` | Revisión rápida del centro: servicios `cpcd`/`wisun-borderrouter`, `tun0`, UDP 1234, panel 8080 y radios. Solo consulta | `bash revisar.sh` |
| `tiempo_union.py` | Tiempo que tarda cada radio en unirse (oído → EAPOL → DHCP → registro), leído del log de wsbrd | `python3 tiempo_union.py [--desde HH:MM:SS] [--detalle]` |
| `medir_alcance.py` | Prueba de alcance: registra ping y señal de un nodo cada 2 s en un CSV (`mediciones/`), con marcas de distancia escritas a mano | `sudo python3 medir_alcance.py [ipv6-del-nodo]` |

Todos leen el estado de wsbrd por D-Bus (`busctl`) o por `journalctl`; necesitan wsbrd corriendo.
