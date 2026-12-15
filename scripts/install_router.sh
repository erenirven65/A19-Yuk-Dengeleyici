#!/usr/bin/env bash
# Calistirilacagi Makine: Router (192.168.101.251 / 192.168.102.251)
# Amac: Router paketlerini kurmak, IP forwarding etkinlestirmek, HAProxy, nftables ve panel servislerini kurmak.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y haproxy nftables iproute2 curl jq tcpdump net-tools python3 rsyslog

# IP forwarding kalici olarak ac
cat >/etc/sysctl.d/99-a19-router.conf <<'EOF'
net.ipv4.ip_forward = 1
net.ipv4.conf.all.rp_filter = 1
EOF
sysctl --system

# Panel ve sonuc dizinleri
mkdir -p /opt/a19-router/results /var/log/a19-router
if [ -f /tmp/a19-deploy/panel.py ]; then
    cp /tmp/a19-deploy/panel.py /opt/a19-router/panel.py
fi
if [ -f /tmp/a19-deploy/a19-panel.service ]; then
    cp /tmp/a19-deploy/a19-panel.service /etc/systemd/system/a19-panel.service
    systemctl daemon-reload
    systemctl enable --now a19-panel.service
fi

echo "[OK] Router temel kurulumu tamamlandi."
