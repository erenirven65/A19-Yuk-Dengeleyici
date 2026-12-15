#!/usr/bin/env bash
# Calistirilacagi Makine: Router (192.168.101.251 / 192.168.102.251)
# Amac: nftables kurallarini dogrulamak, uygulamak ve yeniden baslatmada kalici hale getirmek.
set -euo pipefail

NFT_SRC="${1:-/tmp/a19-deploy/nftables.conf}"
if [ ! -f "$NFT_SRC" ]; then
    echo "HATA: nftables yapilandirma dosyasi bulunamadi: $NFT_SRC" >&2
    exit 1
fi

# Ag arayuzu adlarini dinamik olarak dogrula (enp0s3/enp0s8/enp0s9 disindaysa uyarla)
WAN_IF=$(ip -o route show default | awk '{print $5}' | head -n1 || echo "enp0s3")
LAN1_IF=$(ip -o addr show to 192.168.101.251/24 | awk '{print $2}' | head -n1 || echo "enp0s8")
LAN2_IF=$(ip -o addr show to 192.168.102.251/24 | awk '{print $2}' | head -n1 || echo "enp0s9")

TMP_NFT="/tmp/nftables.resolved.conf"
sed -e "s/define WAN_IF = \".*\"/define WAN_IF = \"$WAN_IF\"/" \
    -e "s/define LAN1_IF = \".*\"/define LAN1_IF = \"$LAN1_IF\"/" \
    -e "s/define LAN2_IF = \".*\"/define LAN2_IF = \"$LAN2_IF\"/" \
    "$NFT_SRC" > "$TMP_NFT"

nft -c -f "$TMP_NFT"
cp "$TMP_NFT" /etc/nftables.conf
chmod 644 /etc/nftables.conf

systemctl enable --now nftables
nft -f /etc/nftables.conf
nft list ruleset
echo "[OK] nftables firewall aktif (WAN=$WAN_IF, LAN1=$LAN1_IF, LAN2=$LAN2_IF, policy=DROP)."
