# Registro de fallas — 7-dic-2026 (pruebas de campo, multisalto)

Topología y distancias: ver `IT-05_ubicaciones.md`. Centro = PC + kit (BR), red WILINK, PAN cc87.

## F1 — d0de cambia de ruta solo (13:42 → 13:50)

- **Qué pasó:** a las 13:42 d0de llegaba por d0df (2 saltos); a las 13:50 llegaba directo al centro (1 salto, −49 dBm). Ese momento los radios aún estaban cerca del centro.
- **Efecto:** el ping de IT-02 a d0de (13:48) no se puede asegurar como 2 saltos.
- **Evidencia:** `IT-02_ruta_antes.log`, `IT-02_ruta_despues.log`.
- **Explicación:** comportamiento normal de RPL: con enlace directo bueno, prefiere 1 salto.

## F2 — Enlace débil d0df ↔ d0de (~119 m)

- **Qué pasó:** con d0de a 2 saltos por d0df, el ping de 100 paquetes dio **28 % de pérdida**, latencia promedio 27 s (máx. 50 s); a las 15:29 d0de ya no respondía. El BR lo oye a −95/−105 dBm.
- **Evidencia:** `IT-05_antes_ping_d0de.log`, `IT-05_antes_ruta_fin.log`.
- **Estado:** abierta. Acción propuesta: acercar d0de a d0df, o poner d117 a mitad de camino (cadena de 3 saltos).

## F3 — Desconexión de d0df (15:31 → 15:34) — prueba de recuperación, no falla

- **Qué pasó:** el usuario **desconectó d0df a propósito** (prueba de recuperación, IT-05 paso 3 / WL-SIS-04) y lo volvió a conectar ~40 s después (dato del usuario). Línea de tiempo según el registro del BR:

  | Hora | Evento | Tiempo desde el corte |
  |---|---|---|
  | 15:31:11.7 | Última trama recibida de d0df (corte) | 0 s |
  | ~15:31:52 | d0df conectado de nuevo (~40 s, según el usuario) | ~40 s |
  | 15:33:38 | Primera trama de d0df: pide padre RPL (DIS) a −61 dBm | 147 s |
  | 15:34:16 | d0df pide dirección (DHCP) | 185 s |
  | 15:34:19 | d0df registrado, directo al centro | 187 s (~147 s desde que se reconectó) |
  | 15:34:24 | d117 registrado de nuevo, directo al centro | 193 s |
  | 15:44 | d0de aún sin registrarse (ver F4) | > 12 min |

- **Efectos:**
  - d117, que iba por d0df, se registra **directo al centro** a los ~202 s (15:34:24), −90 a −102 dBm.
  - d0de pierde su padre (d0df) y **no se vuelve a registrar** (ver F4).
- **Evidencia:** `FALLA_2026-12-07_caida_d0df.log` (etapas de unión con `tiempo_union.py --desde 15:31` + eventos del BR).
- **Estado:** no es falla. Recuperación: d117 volvió a registrarse (directo al centro) a los 193 s del corte; d0df tardó ~147 s desde que se reconectó. La falla real es F4.

## F4 — d0de no se reconecta tras perder a su padre (d0df)

- **Qué pasó:** después de F3, d0de sigue vivo (el BR oye sus anuncios y configuración a −97/−99 dBm a las 15:33:55, 15:35:20, 15:35:40) pero no vuelve a registrarse: ni por d0df ni por d117. A las 15:38 (7 min) solo aparece en la etapa «oído».
- **Referencia:** el 4-dic, radios que no se reiniciaron volvieron en ~5–6 min.
- **Evidencia:** `FALLA_2026-12-07_caida_d0df.log`.
- **Estado:** abierta (resultado abajo).

### Resultado de la observación

- A las **15:44:48 (13,5 min después del corte)** d0de sigue **sin registrarse**: no responde al ping y en el BR no hay DHCP, ARO ni `rpl: transit new` de d0de desde el corte. El BR sigue oyendo sus anuncios (adv) a −100/−103 dBm (15:43:57, 15:44:53): el radio está encendido pero no recupera ruta al centro por sí solo.
- Supera la referencia del 4-dic (5–6 min). **WL-SIS-04 no se cumple para d0de en esta prueba.**
- Nota: en la misma revisión d117 tampoco respondió al ping de `wisun_nodos.py`, pero a los pocos segundos respondió 3/3 (1,3–1,9 s): fue momentáneo.
- Siguiente paso propuesto (sin reiniciar la Pi): detener `gt-mesh` y en la consola del radio d0de `wisun disconnect` + `wisun join_fan11`, y medir cuánto tarda en unirse.

### Recuperación manual: reinicio de la Pi (~15:46)

El usuario desconectó y volvió a conectar la Pi (y con ella el radio d0de):

| Hora | Paso de d0de |
|---|---|
| ~15:46:30 | Pi y radio encendidos |
| 15:47:00 | Pide configuración de la red (cfg-sol): unión desde cero |
| 15:48:33 | Pide padre RPL (DIS) |
| 15:48:52 | Pide dirección (DHCP) al centro |
| 15:48:55 | Registro (ARO) con el centro |
| 15:49:42 | Ruta anunciada: `rpl: transit new`, **padre = centro (1 salto)** |

- Se unió en **~3,2 min** después de encenderlo. No apareció el error del contador de tramas (`frame cnt < cnt-min`) del 5-dic.
- Escogió al **centro** como padre (enlace directo ~187 m, −98/−106 dBm), no a d0df ni a d117 (~119 m).
- Enlace inservible: ping de las 15:49:57 → **80 % de pérdida** (1 de 5, 2,6 s).
- **Conclusiones:** (1) d0de no se reconecta solo cuando cae su padre; solo vuelve reiniciándolo (falla de recuperación, pendiente de analizar). (2) En esta ubicación d0de está al límite con todos (centro y repetidores): hay que reubicarlo o poner un repetidor a mitad de camino.

### Reporte real con d0de en el enlace débil (directo al centro)

- **CR-0034** (LANUBIA turno 32, Salud) llegó al centro a las **15:53:37**, **1 recepción** (sin duplicados). Hora de envío en el celular: por confirmar (~15:50 según el usuario).
- Llegó pese al ~80 % de pérdida en ping: los reintentos de la Pi (40 s, 1, 2, 4, 8, 10 min) lo sacaron adelante, pero con minutos de demora.

## F5 — Red saturada: ningún radio responde (16:24)

- **Qué pasó:** a las 16:24 ninguno de los tres radios responde al ping (d117 tampoco, aunque el BR sigue recibiendo sus tramas a −85/−88 dBm).
- **Causa probable:** el BR reintenta sin parar hacia radios que no contestan: **d0df** (última trama 16:11:54, ¿apagado o movido?) y **d0de** (−100/−104 dBm). Cada envío termina en `tx failure status=NOACK` y el RCP se congestiona: `warning: congestion detected: frame spent 9–10 sec in RCP`, 2–5 veces por minuto desde las 16:02. Los paquetes hacia d117 quedan en cola detrás de esos reintentos.
- **Evidencia:** `FALLA_2026-12-07_congestion.log`.
- **Estado:** abierta. Confirmar el estado de d0df.

## F6 — Reinicio del BR (16:36) y vuelta de los radios

- `sudo systemctl restart wisun-borderrouter` falló la primera vez (16:36:42, `cpc_open_endpoint: Connection reset by peer`: cpcd aún no soltaba al wsbrd anterior); systemd lo reintentó solo y arrancó a las **16:36:47** («Wi-SUN Border Router is ready»).
- **d117:** DHCP 16:42:13, registrado directo al centro 16:42:44 (**~6 min**). Ping 4/4 pero lento (8–10 s).
- **d0df:** ninguna trama desde el reinicio (último dato 16:11:54): apagado o fuera de alcance.
- **d0de:** ninguna trama desde el reinicio (a las 16:43): no se ha vuelto a unir.
- **d0df encendido de nuevo (~16:48):** pide configuración a las 16:48:36 (−84/−90 dBm) y a las **16:50:04 se registra por d117 (2 saltos)**. A las 16:51:34 anuncia tres padres: centro (preferido) y d117 (alterno), es decir, pasa a 1 salto. Evidencia: `IT-05_d0df_via_d117.log`.

## F7 — Tras grabar el firmware nuevo, el BR rechaza la ruta de los radios (17:37–17:47)

- **Contexto:** d117, d0df y d0de grabados con `nodo_socket_2026-12-07_padre-estricto.s37` y `--masserase`.
- **Síntomas:** (a) lejos (−80/−101 dBm) la autenticación arranca y se cae, con NOACK y congestión del RCP (el BR reintenta sin parar hacia d0de, lejano: 41 de 42 envíos fallidos entre 17:38 y 17:43); (b) cerca, d0df y d117 pasan autenticación, DHCP y ARO, pero se quedan en `Configure Routing (4)`.
- **Causa de (b):** el BR descarta el anuncio de ruta: `drop rpl-dao : target=…d0df/128 dao-seq=(cur 250, rcv 244, old)` (d117: rcv 241). El BR guardaba en `/var/lib/wsbrd/rpl-<radio>` la secuencia DAO de antes; los radios borrados reinician la secuencia más abajo y el BR la toma por vieja.
- **Arreglo (17:47):** detener wsbrd, mover `/var/lib/wsbrd/rpl-fd12*` a `/var/lib/wsbrd.rpl-viejo/`, arrancar wsbrd. Rutas aceptadas: d0de 17:48:02, d117 17:48:14, d0df 17:49:12 (todos con padre = centro, cerca del kit). d0df en `Operational (5)`.
- **Ping 5×** (17:49): d0df 0 % (376 ms), d117 0 % (628 ms), d0de 0 % (110 ms). Evidencia: `prueba_firmware_nuevo_cerca_2026-12-07.log`.
- **Regla para el futuro:** cada vez que se graba un radio con `--masserase`, borrar su archivo `rpl-…` del BR (o reiniciar con storage limpio).
- Nota: el CH340 está en **d0df** (no en d117, como se dijo por error entre 17:41 y 17:44).
