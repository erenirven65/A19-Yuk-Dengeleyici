#!/usr/bin/env bash
# Calistirilacagi Makine: Server1 (192.168.101.5)
# Amac: Server1 proje verilerini tarih-saatli arsiv olarak Server2'ye yedeklemek, onceki yedekleri korumak ve SHA256 butunluk kontrolu yapmak.
set -euo pipefail

BACKUP_TARGET_HOST="${BACKUP_TARGET_HOST:-192.168.101.6}"
BACKUP_TARGET_USER="${BACKUP_TARGET_USER:-a19admin}"
BACKUP_REMOTE_DIR="${BACKUP_REMOTE_DIR:-/srv/backups/server1}"
STAGING_DIR="/var/backups/a19-staging"
LOG_FILE="/var/log/a19-backup.log"
SSH_KEY="${SSH_KEY:-/root/.ssh/a19_ed25519}"
TS="$(date -u +%Y%m%d_%H%M%S)"
ARCHIVE_NAME="a19_server1_backup_${TS}.tar.gz"
ARCHIVE_PATH="${STAGING_DIR}/${ARCHIVE_NAME}"
SHA_PATH="${ARCHIVE_PATH}.sha256"

mkdir -p "$STAGING_DIR"
touch "$LOG_FILE"

log() {
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" | tee -a "$LOG_FILE"
}

on_error() {
    log "[ERROR] Yedekleme basarisiz oldu (satir $1)."
}
trap 'on_error $LINENO' ERR

log "[START] Yedekleme baslatiliyor: $ARCHIVE_NAME -> ${BACKUP_TARGET_HOST}:${BACKUP_REMOTE_DIR}"

tar -czf "$ARCHIVE_PATH" \
    --exclude="/opt/a19-backend/venv" \
    --exclude="__pycache__" \
    /opt/a19-backend \
    /etc/a19-backend \
    /etc/systemd/system/a19-backend.service \
    /var/log/a19-backend

(cd "$STAGING_DIR" && sha256sum "$ARCHIVE_NAME" > "$SHA_PATH")
LOCAL_SHA=$(awk '{print $1}' "$SHA_PATH")
log "[INFO] Yerel arsiv olusturuldu. SHA256=$LOCAL_SHA"

SSH_OPTS="-i ${SSH_KEY} -o StrictHostKeyChecking=no -o BatchMode=yes"
ssh $SSH_OPTS "${BACKUP_TARGET_USER}@${BACKUP_TARGET_HOST}" "mkdir -p ${BACKUP_REMOTE_DIR}"
rsync -az --protect-args -e "ssh $SSH_OPTS" "$ARCHIVE_PATH" "$SHA_PATH" "${BACKUP_TARGET_USER}@${BACKUP_TARGET_HOST}:${BACKUP_REMOTE_DIR}/"

REMOTE_CHECK=$(ssh $SSH_OPTS "${BACKUP_TARGET_USER}@${BACKUP_TARGET_HOST}" "cd ${BACKUP_REMOTE_DIR} && sha256sum -c ${ARCHIVE_NAME}.sha256")
log "[OK] Uzak butunluk dogrulamasi basarili: $REMOTE_CHECK"

# Yerel staging alaninda yalnizca son 5 yedegi tut; Server2 uzerindeki arsivler korunur
ls -1t "${STAGING_DIR}"/a19_server1_backup_*.tar.gz 2>/dev/null | tail -n +6 | xargs -r rm -f
ls -1t "${STAGING_DIR}"/a19_server1_backup_*.sha256 2>/dev/null | tail -n +6 | xargs -r rm -f

log "[DONE] Yedekleme basariyla tamamlandi: ${ARCHIVE_NAME}"
