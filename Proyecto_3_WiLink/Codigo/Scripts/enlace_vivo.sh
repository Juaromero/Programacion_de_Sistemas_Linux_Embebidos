#!/usr/bin/env bash
# Mide en vivo el enlace con un radio mientras se acomodan los radios.
# Uso:  bash Codigo/Scripts/enlace_vivo.sh [d0de] [segundos entre pings]
# Ctrl+C para terminar. También guarda todo en /tmp/enlace_vivo.log
ID=${1:-d0de}; CADA=${2:-3}
IP="fd12:3456::4e97:a1ff:fe68:$ID"
MAC=$(echo "$ID" | sed 's/\(..\)\(..\)/\1:\2/')
LOG=/tmp/enlace_vivo.log
ok=0; tot=0
echo "Enlace con $ID ($IP), un ping cada $CADA s.  Ctrl+C para salir." | tee "$LOG"
echo "hora      ping         calidad      señal directa al centro   últimos 10" | tee -a "$LOG"
hist=""
while true; do
  t=$(date +%T)
  r=$(ping -6 -c 1 -W 8 "$IP" 2>/dev/null | grep -oE 'time=[0-9.]+' | cut -d= -f2)
  tot=$((tot+1))
  if [ -n "$r" ]; then
    ok=$((ok+1)); ms=${r%.*}
    if   [ "$ms" -lt 500 ];  then q="BUENO"; s="#"
    elif [ "$ms" -lt 1500 ]; then q="regular"; s="+"
    else q="DÉBIL"; s="-"; fi
    p=$(printf '%6s ms' "$ms")
  else
    q="PERDIDO"; s="x"; p="    ----  "
  fi
  hist="${hist}${s}"; hist="${hist: -10}"
  dbm=$(journalctl -u wisun-borderrouter --since -60s --no-pager 2>/dev/null | grep 'rx-15.4' | grep -i "src:.*$MAC" | tail -1 | grep -oE '\(-?[0-9]+dBm\)')
  printf '%s  %s   %-10s   %-22s   %s   (%d/%d)\n' "$t" "$p" "$q" "${dbm:-no se oye directo}" "$hist" "$ok" "$tot" | tee -a "$LOG"
  sleep "$CADA"
done
