#!/bin/bash
# GT - Cambia wlan0 entre modo cliente (gestion) y punto de acceso.
#
#   sudo gt-ap-mode.sh ap        -> wlan0 pasa a punto de acceso (persistente)
#   sudo gt-ap-mode.sh client    -> wlan0 vuelve a NetworkManager
#   sudo gt-ap-mode.sh status
#
# wlan0 es la unica radio de la Pi: o es cliente o es AP, nunca las dos cosas.
# En modo AP se saca de NetworkManager de forma PERSISTENTE, para que no vuelva
# a asociarse sola a la red del telefono en el proximo arranque.
set -uo pipefail

IFACE="${GT_AP_IFACE:-wlan0}"
MGMT="${GT_MGMT_IFACE:-eth0}"
CLIENT_CONN="${GT_CLIENT_CONN:-netplan-wlan0-Redmi13}"
NM_CONF="/etc/NetworkManager/conf.d/90-gt-wlan0-unmanaged.conf"

ok()   { printf '\033[1;32m  ok\033[0m  %s\n' "$*"; }
warn() { printf '\033[1;33m  !!\033[0m  %s\n' "$*"; }
err()  { printf '\033[1;31m  xx\033[0m  %s\n' "$*"; }

mgmt_ready() { ip -4 addr show "$MGMT" 2>/dev/null | grep -q 'inet '; }

nm_persist_unmanaged() {
    install -d -m 755 /etc/NetworkManager/conf.d
    cat > "$NM_CONF" <<EOF
# GT: $IFACE es el punto de acceso y lo gobierna hostapd.
# NetworkManager no debe tocarlo ni reconectarlo como cliente.
[keyfile]
unmanaged-devices=interface-name:$IFACE
EOF
}

nm_persist_managed() {
    rm -f "$NM_CONF"
}

status() {
    echo "interfaz AP   : $IFACE"
    ip -4 -br addr show "$IFACE" 2>/dev/null || echo "  (no existe)"
    echo "hostapd       : $(systemctl is-active hostapd 2>/dev/null)"
    echo "gt-dnsmasq    : $(systemctl is-active gt-dnsmasq 2>/dev/null)"
    echo "gt-firewall   : $(systemctl is-active gt-firewall 2>/dev/null)"
    echo "NM lo ignora  : $([ -f "$NM_CONF" ] && echo si || echo no)"
    echo "ahorro energia: $(iw dev "$IFACE" get power_save 2>/dev/null | sed 's/^[^:]*: //' || echo '?')"
    if mgmt_ready; then
        echo "gestion       : $MGMT lista ($(ip -4 -br addr show "$MGMT" | awk '{print $3}'))"
    else
        warn "gestion: $MGMT sin IP (sin cable). Activar el AP cortaria el SSH."
    fi
}

case "${1:-status}" in
client)
    systemctl stop gt-firewall.service gt-dnsmasq.service gt-netup.service hostapd.service 2>/dev/null
    nft delete table inet gtfw 2>/dev/null
    nm_persist_managed
    systemctl reload NetworkManager 2>/dev/null || true
    sleep 2
    nmcli device set "$IFACE" managed yes 2>/dev/null
    nmcli connection up "$CLIENT_CONN" 2>/dev/null || warn "no se pudo levantar $CLIENT_CONN; levantala a mano con nmcli"
    ok "$IFACE devuelta a NetworkManager (modo cliente)"
    ;;
ap)
    if ! mgmt_ready; then
        err "no hay ruta de gestion por $MGMT."
        err "Conecta el cable Ethernet primero: si el AP sube ahora, perdes el SSH."
        err "Para forzarlo igual: GT_FORCE=1 $0 ap"
        [ "${GT_FORCE:-0}" = "1" ] || exit 1
    fi
    warn "tomando $IFACE para el punto de acceso"
    nm_persist_unmanaged
    systemctl reload NetworkManager 2>/dev/null || true
    sleep 1
    nmcli device set "$IFACE" managed no 2>/dev/null
    nmcli device disconnect "$IFACE" 2>/dev/null
    sleep 1
    # Quitar direcciones heredadas del modo cliente antes de que hostapd tome
    # la interfaz (si no, queda la IP del hotspot de gestion pegada).
    ip addr flush dev "$IFACE" scope global 2>/dev/null || true
    ip link set "$IFACE" up 2>/dev/null || true
    # El ahorro de energia del chip Wi-Fi provoca cortes y latencia alta.
    iw dev "$IFACE" set power_save off 2>/dev/null || true
    # El firewall va ANTES que hostapd y el DHCP: sin reglas no se levanta el AP.
    systemctl restart gt-firewall.service || { err "firewall no aplicado: el AP NO se levanta"; exit 1; }
    nft list table inet gtfw >/dev/null 2>&1 || { err "tabla inet gtfw ausente: el AP NO se levanta"; exit 1; }
    systemctl restart hostapd.service || { err "hostapd fallo"; exit 1; }
    sleep 2
    systemctl restart gt-netup.service || { err "gt-netup fallo"; exit 1; }
    ok "AP activo: $(grep -m1 '^ssid=' /etc/hostapd/hostapd.conf | cut -d= -f2) en $IFACE"
    ip -4 -br addr show "$IFACE"
    ;;
status) status ;;
*) echo "uso: $0 {ap|client|status}"; exit 2 ;;
esac
