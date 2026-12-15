#!/usr/bin/env bash
# Calistirilacagi Makine: Server2 (192.168.101.6)
# Amac: Backend uygulamasini, CPUQuota=%30 systemd servisini ve yedekleme hedef dizinini kurmak.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-pip strace linux-tools-common linux-tools-generic rsync curl jq netcat-openbsd
apt-get install -y "linux-tools-$(uname -r)" || true

if ! id -u a19app >/dev/null 2>&1; then
    useradd --system --no-create-home --shell /usr/sbin/nologin a19app
fi

mkdir -p /opt/a19-backend /var/log/a19-backend /etc/a19-backend /srv/backups/server1
cp /tmp/a19-deploy/app.py /opt/a19-backend/app.py
cp /tmp/a19-deploy/requirements.txt /opt/a19-backend/requirements.txt

if [ ! -d /opt/a19-backend/venv ]; then
    python3 -m venv /opt/a19-backend/venv
fi
/opt/a19-backend/venv/bin/pip install --no-cache-dir -r /opt/a19-backend/requirements.txt

chown -R a19app:a19app /opt/a19-backend /var/log/a19-backend
chown -R a19admin:a19admin /srv/backups/server1
chmod 750 /var/log/a19-backend
chmod 750 /srv/backups/server1

cp /tmp/a19-deploy/a19-backend.server2.service /etc/systemd/system/a19-backend.service
systemctl daemon-reload
systemctl enable --now a19-backend.service

systemctl --no-pager status a19-backend.service
echo "[OK] Server2 kurulumu tamamlandi (CPUQuota=30%)."
