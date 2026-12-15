#!/usr/bin/env bash
# Calistirilacagi Makine: Client1 (192.168.102.5)
# Amac: HTTP yuk testi araclarini (wrk, hey / apache2-utils, python3) kurmak.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y wrk apache2-utils curl jq python3 python3-pip netcat-openbsd

# hey araci yoksa veya ek olarak yuklenecekse kontrol et (wrk ve ab paketlerden hazir gelir)
if ! command -v hey >/dev/null 2>&1; then
    apt-get install -y hey || true
fi

mkdir -p /opt/a19-tests/results /opt/a19-tests/logs
echo "[OK] Client1 kurulumu tamamlandi."
