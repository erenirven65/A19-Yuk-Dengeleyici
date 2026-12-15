#!/usr/bin/env bash
# Calistirilacagi Makine: Server1 (192.168.101.5)
# Amac: Server2 uzerindeki en guncel (veya belirtilen) yedekten SHA256 dogrulamasi yaparak geri yukleme denemek.
set -euo pipefail

BACKUP_TARGET_HOST="${BACKUP_TARGET_HOST:-192.168.101.6}"
BACKUP_TARGET_USER="${BACKUP_TARGET_USER:-a19admin}"
BACKUP_REMOTE_DIR="${BACKUP_REMOTE_DIR:-/srv/backups/server1}"
SSH_KEY="${SSH_KEY:-/root/.ssh/a19_ed25519}"
RESTORE_DIR="${1:-/tmp/a19-restore-test}"
ARCHIVE_ARG="${2:-latest}"

SSH_OPTS="-i ${SSH_KEY} -o StrictHostKeyChecking=no -o BatchMode=yes"
mkdir -p "$RESTORE_DIR"

if [ "$ARCHIVE_ARG" = "latest" ]; then
    ARCHIVE_NAME=$(ssh $SSH_OPTS "${BACKUP_TARGET_USER}@${BACKUP_TARGET_HOST}" "ls -1t ${BACKUP_REMOTE_DIR}/a19_server1_backup_*.tar.gz | head -n1 | xargs -n1 basename")
else
    ARCHIVE_NAME="$ARCHIVE_ARG"
fi

if [ -z "$ARCHIVE_NAME" ]; then
    echo "HATA: Uzak sunucuda yedek bulunamadi." >&2
    exit 1
fi

echo "[INFO] Geri yukleme icin secilen yedek: $ARCHIVE_NAME -> $RESTORE_DIR"
scp $SSH_OPTS "${BACKUP_TARGET_USER}@${BACKUP_TARGET_HOST}:${BACKUP_REMOTE_DIR}/${ARCHIVE_NAME}" "${RESTORE_DIR}/"
scp $SSH_OPTS "${BACKUP_TARGET_USER}@${BACKUP_TARGET_HOST}:${BACKUP_REMOTE_DIR}/${ARCHIVE_NAME}.sha256" "${RESTORE_DIR}/"

(cd "$RESTORE_DIR" && sha256sum -c "${ARCHIVE_NAME}.sha256")
tar -xzf "${RESTORE_DIR}/${ARCHIVE_NAME}" -C "$RESTORE_DIR"

if [ -f "${RESTORE_DIR}/opt/a19-backend/app.py" ]; then
    echo "[OK] Geri yukleme dogrulandi: ${RESTORE_DIR}/opt/a19-backend/app.py mevcut."
else
    echo "[ERROR] Geri yuklenen icerikte app.py bulunamadi!" >&2
    exit 1
fi
