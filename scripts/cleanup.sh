#!/usr/bin/env bash
# Calistirilacagi Makine: Router
# Amac: tc netem ayarlarini temizlemek ve agi normal haline getirmek (tekrar calistirmaya guvenli).
set -uo pipefail

for IFACE in enp0s8 enp0s9; do
    if ip link show "$IFACE" >/dev/null 2>&1; then
        tc qdisc del dev "$IFACE" root 2>/dev/null || true
        echo "[$IFACE] $(tc qdisc show dev "$IFACE" | head -n1)"
    fi
done
echo "[OK] tc netem temizlendi."
