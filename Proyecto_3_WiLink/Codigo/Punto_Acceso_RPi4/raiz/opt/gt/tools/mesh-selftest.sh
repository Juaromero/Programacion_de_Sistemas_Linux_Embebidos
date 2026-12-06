#!/bin/bash
# GT - Prueba de extremo a extremo del puente UART con el simulador del radio
# y del centro WILINK v2. No necesita radio ni hardware.
#
#   sudo bash /opt/gt/tools/mesh-selftest.sh
#
# AISLADA: usa su propio directorio temporal, su propia base SQLite y su propio
# backend (puerto 18000). No toca /opt/gt/data, ni el gt-backend real, ni el
# radio, ni gt-mesh.service. Falla si no hay confirmacion del centro.

set -uo pipefail

APP="${GT_APP_DIR:-/opt/gt/app}"
TOOLS="${GT_TOOLS_DIR:-/opt/gt/tools}"
PY="${GT_PY:-/opt/gt/venv/bin/python}"
PORT_API="${GT_SELFTEST_PORT:-18000}"
API="http://127.0.0.1:${PORT_API}"
WORK="$(mktemp -d /tmp/gt-selftest.XXXXXX)"
DB="$WORK/gt.db"

pass=0
fail=0
ok()   { printf '  \033[1;32mPASS\033[0m %s\n' "$*"; pass=$((pass+1)); }
bad()  { printf '  \033[1;31mFAIL\033[0m %s\n' "$*"; fail=$((fail+1)); }
info() { printf '\n\033[1;34m==>\033[0m %s\n' "$*"; }

cleanup() {
    for pid in ${MESH_PID:-} ${SIM_PID:-} ${API_PID:-}; do
        kill "$pid" 2>/dev/null
    done
    wait 2>/dev/null
    if [ -n "${GT_SELFTEST_KEEP:-}" ]; then
        echo "logs conservados en $WORK"
    else
        rm -rf "$WORK"
    fi
}
trap cleanup EXIT

# Entorno comun de mesh.py: todo dentro de $WORK.
mesh_env() {  # exec: el PID en segundo plano es el de python, no un subshell
    exec env GT_DB_PATH="$DB" GT_MESH_PORT="$1" GT_POINT_NAME=LaNubia \
        GT_MESH_STATUS_PATH="$WORK/mesh-status.json" \
        GT_MESH_SOCKETS_PATH="$WORK/mesh-sockets.json" \
        GT_MESH_LOCK="$WORK/gt-mesh.lock" \
        GT_MESH_POLL_SECONDS=1 GT_MESH_ACK_WAIT=4 GT_MESH_ACK_POLL=0.5 \
        GT_MESH_DEBUG=1 "${@:2}"
}

start_sim() {  # start_sim VAR=valor ...  -> deja SIM_PID y PTY
    : > "$WORK/sim.port"
    env GT_SIM_LOG="$WORK/payloads.log" GT_SIM_CMDLOG="$WORK/cmds.log" "$@" \
        $PY "$TOOLS/mesh_sim.py" >"$WORK/sim.port" 2>"$WORK/sim.err" &
    SIM_PID=$!
    for _ in $(seq 1 40); do [ -s "$WORK/sim.port" ] && break; sleep 0.1; done
    PTY=$(head -1 "$WORK/sim.port")
}

start_mesh() {
    mesh_env "$PTY" "$@" $PY "$APP/mesh.py" >>"$WORK/mesh.log" 2>&1 &
    MESH_PID=$!
}

stop_pid() { [ -n "${1:-}" ] && kill "$1" 2>/dev/null && wait "$1" 2>/dev/null; }

sql() {  # sql "SELECT ..." [args...] -> una fila separada por |
    $PY - "$DB" "$@" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
r = c.execute(sys.argv[2], sys.argv[3:]).fetchone()
print("|".join("" if v is None else str(v) for v in r) if r else "")
PY
}

new_report() {  # new_report tipo sector descripcion -> id
    curl -s -m 5 -X POST "$API/api/reports" -H 'Content-Type: application/json' \
        -d "{\"tipo\":\"$1\",\"sector\":\"$2\",\"descripcion\":\"$3\"}" |
        $PY -c "import sys,json;print(json.load(sys.stdin).get('id',''))"
}

wait_state() {  # wait_state id estado segundos
    local s=""
    for _ in $(seq 1 "$3"); do
        s=$(sql "SELECT sync_state FROM reports WHERE id=?" "$1")
        [ "$s" = "$2" ] && break
        sleep 1
    done
    printf '%s' "$s"
}

# ---------------------------------------------------------------------------
info "0. Entorno aislado ($WORK)"
# ---------------------------------------------------------------------------
$PY -c "import serial, fastapi, uvicorn" \
    && ok "pyserial y backend importables" || { bad "faltan dependencias Python"; exit 1; }
( cd "$APP" && GT_DB_PATH="$DB" GT_MESH_STATUS_PATH="$WORK/mesh-status.json" exec $PY -m uvicorn main:app \
      --host 127.0.0.1 --port "$PORT_API" --log-level warning ) >"$WORK/api.log" 2>&1 &
API_PID=$!
for _ in $(seq 1 50); do curl -fsS -m 1 "$API/api/health" >/dev/null 2>&1 && break; sleep 0.2; done
curl -fsS -m 2 "$API/api/health" >/dev/null && ok "backend de prueba en :$PORT_API (base $DB)" \
    || { bad "el backend de prueba no arranco"; cat "$WORK/api.log"; exit 1; }

# ---------------------------------------------------------------------------
info "1. Envio y confirmacion OK|LANUBIA|n|CR-xxxx"
# ---------------------------------------------------------------------------
start_sim
[ -n "$PTY" ] && ok "simulador en $PTY" || { bad "sin PTY"; exit 1; }
start_mesh
RID=$(new_report S "Bloque H, piso 2" "Persona herida en las escaleras")
[ -n "$RID" ] && ok "reporte creado: $RID" || bad "no se creo el reporte"

STATE=$(wait_state "$RID" synced 30)
[ "$STATE" = "synced" ] && ok "estado final: synced" || bad "sin confirmacion del centro (estado: $STATE)"
REMOTE=$(sql "SELECT remote_id FROM reports WHERE id=?" "$RID")
[[ "$REMOTE" =~ ^CR-[0-9]+$ ]] && ok "remote_id = $REMOTE" || bad "remote_id invalido: '$REMOTE'"
[ -n "$(sql "SELECT confirmed_at FROM reports WHERE id=?" "$RID")" ] \
    && ok "confirmed_at guardado" || bad "sin confirmed_at"

LAST=$(tail -1 "$WORK/payloads.log" 2>/dev/null)
echo "     payload: $LAST"
printf '%s' "$LAST" | $PY -c '
import sys, re
p = sys.stdin.read()
rid = sys.argv[1]
f = p.split("|")
assert len(f) == 8, f"8 campos, llegaron {len(f)}"
assert f[0] == "LANUBIA", f[0]
assert f[1] == str(int(rid.split("-")[-1])), (f[1], rid)
assert f[2] == "T1", f"tipo S debe ser T1: {f[2]}"
assert f[3] == "C0", f[3]
assert f[4] and f[5], "sector y nombre obligatorios"
assert p.isascii() and " " not in p and ";" not in p and "\"" not in p
assert len(p.encode()) <= 180, len(p.encode())
' "$RID" && ok "mensaje cumple el contrato (8 campos, ASCII, <= 180 bytes)" || bad "mensaje fuera de contrato"
STORED=$(sql "SELECT payload FROM reports WHERE id=?" "$RID")
[ "$STORED" = "$LAST" ] && ok "payload guardado en la base" || bad "payload guardado distinto: '$STORED'"

LINK=$($PY -c "import json;print(json.load(open('$WORK/mesh-status.json'))['link'])" 2>/dev/null)
[ "$LINK" = "up" ] && ok "estado publicado: link=up" || bad "estado: link=$LINK"

# Respuesta solo en el socket cliente (como el centro real).
SOCK=$($PY -c "import json;print(json.load(open('$WORK/mesh-sockets.json'))['own'])" 2>/dev/null)
grep -q "^wisun socket_read " "$WORK/cmds.log" && ok "confirmacion leida con socket_read (sockets propios: $SOCK)" \
    || bad "no se uso socket_read"
! grep -qE "^wisun socket_close (1|2|3)$" "$WORK/cmds.log" && ok "sin barrido de sockets" || bad "hubo barrido de sockets"

# ---------------------------------------------------------------------------
info "2. Caida de gt-mesh: al volver cierra SOLO sus sockets viejos"
# ---------------------------------------------------------------------------
OLD=$($PY -c "import json;print(' '.join(map(str,json.load(open('$WORK/mesh-sockets.json'))['own'])))")
kill -9 "$MESH_PID" 2>/dev/null; wait "$MESH_PID" 2>/dev/null; MESH_PID=""
[ -n "$OLD" ] && ok "socket(s) anotados tras la caida: $OLD" || bad "no quedo anotado el socket"
: > "$WORK/cmds.log"
start_mesh
sleep 4
for s in $OLD; do
    grep -qx "wisun socket_close $s" "$WORK/cmds.log" && ok "cerro el socket viejo $s al arrancar" \
        || bad "no cerro el socket viejo $s"
done
CLOSES=$(grep -c "^wisun socket_close" "$WORK/cmds.log")
[ "$CLOSES" -eq $(echo $OLD | wc -w) ] && ok "solo cerro los propios ($CLOSES)" || bad "cerro $CLOSES sockets"
stop_pid "$MESH_PID"; MESH_PID=""
OWN=$($PY -c "import json;print(json.load(open('$WORK/mesh-sockets.json'))['own'])")
[ "$OWN" = "[]" ] && ok "al detenerse cerro su socket (registro vacio)" || bad "registro tras detener: $OWN"
stop_pid "$SIM_PID"; SIM_PID=""

# ---------------------------------------------------------------------------
info "3. El centro responde ERR: estado rejected, sin reintentos"
# ---------------------------------------------------------------------------
start_sim GT_SIM_REJECT=1
start_mesh
RID=$(new_report R "Sector 9" "Personas atrapadas")
STATE=$(wait_state "$RID" rejected 30)
[ "$STATE" = "rejected" ] && ok "estado: rejected" || bad "estado: $STATE (esperaba rejected)"
ERRTXT=$(sql "SELECT last_sync_error FROM reports WHERE id=?" "$RID")
[[ "$ERRTXT" == centro:* ]] && ok "motivo guardado: $ERRTXT" || bad "motivo: '$ERRTXT'"
N1=$(grep -c "|$(printf '%d' "${RID##*-}" 2>/dev/null)|" "$WORK/payloads.log" 2>/dev/null || echo 0)
sleep 5
N2=$(grep -c "|$(printf '%d' "${RID##*-}" 2>/dev/null)|" "$WORK/payloads.log" 2>/dev/null || echo 0)
[ "$N1" = "$N2" ] && ok "no se reenvia un rechazado" || bad "se reenvio un rechazado ($N1 -> $N2)"
DELIV=$(curl -s "$API/api/reports/$RID" | $PY -c "import sys,json;print(json.load(sys.stdin)['delivery'])")
[ "$DELIV" = "rechazado" ] && ok "API publica delivery=rechazado" || bad "delivery=$DELIV"
stop_pid "$MESH_PID"; MESH_PID=""; stop_pid "$SIM_PID"; SIM_PID=""

# ---------------------------------------------------------------------------
info "4. Nodo SIN unir a la red: no debe enviar nada"
# ---------------------------------------------------------------------------
: > "$WORK/payloads.log"
start_sim GT_SIM_JOIN=0
start_mesh
RID=$(new_report I "Puente" "Via cerrada")
sleep 4
LINK=$($PY -c "import json;print(json.load(open('$WORK/mesh-status.json'))['link'])" 2>/dev/null)
JOIN=$($PY -c "import json;print(json.load(open('$WORK/mesh-status.json')).get('join_state') or '')" 2>/dev/null)
[ "$LINK" = "joining" ] && ok "link=joining mientras el nodo busca red" || bad "link=$LINK (esperaba joining)"
[ "$JOIN" = "Select PAN" ] && ok "join_state detectado: $JOIN" || bad "join_state=$JOIN"
[ ! -s "$WORK/payloads.log" ] && ok "no transmitio nada" || bad "transmitio sin red"
stop_pid "$MESH_PID"; MESH_PID=""; stop_pid "$SIM_PID"; SIM_PID=""

# ---------------------------------------------------------------------------
info "5. Sin respuesta del centro: queda en cola con espera creciente"
# ---------------------------------------------------------------------------
: > "$WORK/payloads.log"
start_sim GT_SIM_DROP=1.0
start_mesh
sleep 12
ROW=$(sql "SELECT sync_state, sync_attempts, sync_after, last_sync_error FROM reports WHERE id=?" "$RID")
echo "     $RID: $ROW"
IFS='|' read -r ST AT AFTER ERRM <<<"$ROW"
[ "$ST" = "sent" ] && [ "$AT" = "1" ] && ok "1 intento, sigue en cola (sent)" || bad "estado=$ST intentos=$AT"
$PY - "$AFTER" <<'PY' && ok "siguiente intento en ~1 min" || bad "sync_after inesperado: $AFTER"
import sys
from datetime import datetime, timezone
d = (datetime.fromisoformat(sys.argv[1]) - datetime.now(timezone.utc)).total_seconds()
assert 30 <= d <= 61, d
PY
SENT=$(wc -l <"$WORK/payloads.log")
[ "$SENT" -eq 1 ] && ok "no satura la malla (1 envio en 12 s)" || bad "$SENT envios en 12 s"

echo
echo "==============================================="
printf '  %d pruebas OK, %d fallidas\n' "$pass" "$fail"
echo "==============================================="
[ "$fail" -eq 0 ]
