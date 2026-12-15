#!/usr/bin/env bash
# Calistirilacagi Makine: Server1 (192.168.101.5)
# Amac: Backend uygulamasini, systemd servisini (CPUQuota=100%), izleme ve yedekleme araclarini kurmak.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-pip strace linux-tools-common linux-tools-generic rsync curl jq netcat-openbsd
apt-get install -y "linux-tools-$(uname -r)" || true

# Ayri sistem kullanicisi olustur
if ! id -u a19app >/dev/null 2>&1; then
    useradd --system --no-create-home --shell /usr/sbin/nologin a19app
fi

mkdir -p /opt/a19-backend /var/log/a19-backend /etc/a19-backend /var/backups/a19-staging
cp /tmp/a19-deploy/app.py /opt/a19-backend/app.py
cp /tmp/a19-deploy/requirements.txt /opt/a19-backend/requirements.txt

if [ ! -d /opt/a19-backend/venv ]; then
    python3 -m venv /opt/a19-backend/venv
fi
/opt/a19-backend/venv/bin/pip install --no-cache-dir -r /opt/a19-backend/requirements.txt

chown -R a19app:a19app /opt/a19-backend /var/log/a19-backend
chmod 750 /var/log/a19-backend

cp /tmp/a19-deploy/a19-backend.server1.service /etc/systemd/system/a19-backend.service
systemctl daemon-reload
systemctl enable --now a19-backend.service

# Yedekleme servisi ve timer (her gece Server1 -> Server2)
if [ -f /tmp/a19-deploy/backup.sh ]; then
    cp /tmp/a19-deploy/backup.sh /usr/local/bin/a19-backup.sh
    chmod 755 /usr/local/bin/a19-backup.sh
fi
if [ -f /tmp/a19-deploy/restore_backup.sh ]; then
    cp /tmp/a19-deploy/restore_backup.sh /usr/local/bin/a19-restore-backup.sh
    chmod 755 /usr/local/bin/a19-restore-backup.sh
fi
if [ -f /tmp/a19-deploy/a19-backup.service ]; then
    cp /tmp/a19-deploy/a19-backup.service /etc/systemd/system/a19-backup.service
    cp /tmp/a19-deploy/a19-backup.timer /etc/systemd/system/a19-backup.timer
    systemctl daemon-reload
    systemctl enable --now a19-backup.timer
fi

systemctl --no-pager status a19-backend.service
echo "[OK] Server1 kurulumu tamamlandi."
