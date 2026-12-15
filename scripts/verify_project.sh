#!/usr/bin/env bash
# Calistirilacagi Makine: Router
# Amac: Tum sistem bilesenlerini, firewall DROP politikasini, HAProxy, backend ve yedeklemeyi dogrulamak.
set -euo pipefail

SSH_USER="${SSH_USER:-a19admin}"
SSH_KEY="${SSH_KEY:-/root/.ssh/a19_ed25519}"
SSH_OPTS="-i ${SSH_KEY} -o StrictHostKeyChecking=no -o BatchMode=yes"

echo "=== 1. IP Forwarding ve Rotalar ==="
sysctl net.ipv4.ip_forward
ip -brief addr

echo "=== 2. Firewall DROP Politikasi ==="
nft list chain inet a19_filter input | grep -E "policy drop|NFT-"
nft list chain inet a19_filter forward | grep -E "policy drop|NFT-"

echo "=== 3. HAProxy ve Backend Durumlari ==="
systemctl is-active haproxy
haproxy -c -f /etc/haproxy/haproxy.cfg
curl -s http://192.168.102.251/info
echo ""
curl -s "http://127.0.0.1:8404/stats;csv" | grep app_backends || true

echo "=== 4. Server1 & Server2 systemd Durumu ==="
ssh $SSH_OPTS "${SSH_USER}@192.168.101.5" "systemctl is-active a19-backend && systemctl is-active a19-backup.timer"
ssh $SSH_OPTS "${SSH_USER}@192.168.101.6" "systemctl is-active a19-backend && systemctl show a19-backend -p CPUQuotaPerSecUSec"

echo "=== 5. Yedekleme ve Geri Yukleme Dogrulamasi ==="
ssh $SSH_OPTS "${SSH_USER}@192.168.101.5" "sudo /usr/local/bin/a19-backup.sh && sudo /usr/local/bin/a19-restore-backup.sh /tmp/a19-verify-restore latest"

echo "[OK] Tum sistem dogrulamalari basariyla tamamlandi."
