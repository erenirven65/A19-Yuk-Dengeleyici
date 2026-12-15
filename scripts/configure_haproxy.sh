#!/usr/bin/env bash
# Calistirilacagi Makine: Router (192.168.101.251 / 192.168.102.251)
# Amac: Uc algoritma icin HAProxy yapilandirma sablonlarini yerlestirmek ve varsayilan algoritmayi etkinlestirmek.
set -euo pipefail

SRC_DIR="${1:-/tmp/a19-deploy}"
mkdir -p /etc/haproxy/profiles

for algo in roundrobin leastconn weighted; do
    if [ ! -f "$SRC_DIR/haproxy-${algo}.cfg" ]; then
        echo "HATA: $SRC_DIR/haproxy-${algo}.cfg bulunamadi" >&2
        exit 1
    fi
    cp "$SRC_DIR/haproxy-${algo}.cfg" "/etc/haproxy/profiles/haproxy-${algo}.cfg"
    haproxy -c -f "/etc/haproxy/profiles/haproxy-${algo}.cfg"
done

systemctl enable haproxy
cp /etc/haproxy/profiles/haproxy-roundrobin.cfg /etc/haproxy/haproxy.cfg
echo "roundrobin" > /etc/haproxy/active_algorithm.txt
haproxy -c -f /etc/haproxy/haproxy.cfg
systemctl restart haproxy

echo "[OK] HAProxy yapilandirildi ve roundrobin ile baslatildi."
