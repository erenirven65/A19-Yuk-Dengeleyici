#!/usr/bin/env bash
# Calistirilacagi Makine: Router (192.168.101.251 / 192.168.102.251)
# Kullanim: ./set_algorithm.sh [roundrobin|leastconn|weighted]
set -euo pipefail

ALGO="${1:-}"
case "$ALGO" in
    roundrobin|leastconn|weighted) ;;
    *)
        echo "Kullanim: $0 {roundrobin|leastconn|weighted}" >&2
        exit 1
        ;;
esac

PROFILE="/etc/haproxy/profiles/haproxy-${ALGO}.cfg"
if [ ! -f "$PROFILE" ]; then
    echo "HATA: Profil bulunamadi: $PROFILE" >&2
    exit 1
fi

haproxy -c -f "$PROFILE"
cp "$PROFILE" /etc/haproxy/haproxy.cfg
haproxy -c -f /etc/haproxy/haproxy.cfg
systemctl reload haproxy
echo "$ALGO" > /etc/haproxy/active_algorithm.txt

echo "[OK] HAProxy algoritmasi degistirildi ve dogrulandi: $ALGO"
