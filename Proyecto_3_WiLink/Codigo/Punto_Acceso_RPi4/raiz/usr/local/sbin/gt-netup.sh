#!/bin/bash
# GT - Configura la direccion del AP y deja el DHCP en marcha.
set -euo pipefail

IFACE="wlan0"
ADDR="192.168.50.1/24"

for _ in $(seq 1 30); do
    [ -e "/sys/class/net/${IFACE}" ] && break
    sleep 1
done

if [ ! -e "/sys/class/net/${IFACE}" ]; then
    logger -t gt-netup "ERROR: ${IFACE} no existe"
    exit 1
fi

ip link set dev "${IFACE}" up
ip addr replace "${ADDR}" dev "${IFACE}"

# Aislamiento: el AP no enruta trafico hacia otras redes.
sysctl -q -w "net.ipv4.conf.${IFACE}.forwarding=0" 2>/dev/null || true
sysctl -q -w "net.ipv4.conf.${IFACE}.send_redirects=0" 2>/dev/null || true

systemctl restart gt-dnsmasq.service

logger -t gt-netup "${IFACE} configurado con ${ADDR}; DHCP activo"
