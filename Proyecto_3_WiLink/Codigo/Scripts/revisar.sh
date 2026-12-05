#!/usr/bin/env bash
# Revisa de un vistazo si el centro WILINK está funcionando.
# Uso:  bash Codigo/Scripts/revisar.sh
# Solo consulta: no arranca, no detiene ni cambia nada.

ok()  { printf '  \e[32m✔\e[0m %s\n' "$1"; }
mal() { printf '  \e[31m✘\e[0m %s\n' "$1"; FALLAS=$((FALLAS+1)); }
FALLAS=0

echo "== Red Wi-SUN"
for s in cpcd wisun-borderrouter; do
  if systemctl is-active --quiet "$s"; then ok "$s activo"; else mal "$s NO está activo  →  sudo systemctl start wisun-borderrouter"; fi
done
if ip -6 addr show tun0 2>/dev/null | grep -q 'fd12:3456::'; then ok "tun0 con IPv6 del centro"; else mal "tun0 no existe (wsbrd no ha terminado de arrancar)"; fi

echo "== Centro de recepción"
if ss -lun | grep -q ':1234 '; then ok "escuchando reportes en UDP 1234"; else mal "nadie escucha en 1234  →  cd Codigo/Centro_PC && python3 centro.py"; fi
if curl -s -m 3 -o /dev/null -w '%{http_code}' http://localhost:8080/api/estado | grep -q 200; then
  ok "panel respondiendo en http://localhost:8080"
else
  mal "el panel no responde en el puerto 8080"
fi

echo "== Radios (ping, ~10 s)"
python3 "$(dirname "$0")/wisun_nodos.py" 2>/dev/null | sed -n '3,20p' | grep -v '^$' || mal "no se pudo leer la lista de radios de wsbrd"

echo
if [ "$FALLAS" -eq 0 ]; then echo "Todo funcionando."; else echo "$FALLAS problema(s): revisa las líneas con ✘."; fi
