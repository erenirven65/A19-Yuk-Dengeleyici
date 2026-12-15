#!/usr/bin/env bash
# Calistirilacagi Makine: Router (testleri Client1 ve Server1 uzerinden SSH ile calistirir)
# Amac: nftables DROP politikasini otomatik dogrulamak: izinli portlar acik, digerleri kapali,
#       LAN2 -> LAN1 backend bypass engelli, reddedilenler loglaniyor, NAT calisiyor.
set -uo pipefail
SSH_KEY="${SSH_KEY:-/root/.ssh/a19_ed25519}"
SSH_OPTS="-i ${SSH_KEY} -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5"
RESULTS_DIR="${RESULTS_DIR:-/opt/a19-router/results}"
OUT="${RESULTS_DIR}/firewall_tests.csv"
mkdir -p "$RESULTS_DIR"
echo "timestamp,source,test,target,expected,observed,result" > "$OUT"
PASS=0; FAIL=0

check() { # check <src_alias> <src_ip> <desc> <target> <port> <expected:open|closed>
    local src="$1" sip="$2" desc="$3" tgt="$4" port="$5" exp="$6" obs
    if ssh $SSH_OPTS "a19admin@${sip}" "nc -z -w 2 ${tgt} ${port}" >/dev/null 2>&1; then obs=open; else obs=closed; fi
    local res=PASS; [ "$obs" = "$exp" ] || res=FAIL
    [ "$res" = PASS ] && PASS=$((PASS+1)) || FAIL=$((FAIL+1))
    echo "$(date -u +%FT%TZ),${src},${desc},${tgt}:${port},${exp},${obs},${res}" | tee -a "$OUT"
}

C1=192.168.102.5; S1=192.168.101.5
check client1 $C1 "HAProxy HTTP"          192.168.102.251 80   open
check client1 $C1 "HAProxy stats"         192.168.102.251 8404 open
check client1 $C1 "Web panel"             192.168.102.251 8080 open
check client1 $C1 "SSH yonetim"           192.168.102.251 22   open
check client1 $C1 "Kapali port 3306"      192.168.102.251 3306 closed
check client1 $C1 "Kapali port 8000"      192.168.102.251 8000 closed
check client1 $C1 "Backend bypass S1"     192.168.101.5   8000 closed
check client1 $C1 "Backend bypass S2"     192.168.101.6   8000 closed
check client1 $C1 "LAN1 SSH bypass"       192.168.101.5   22   closed
check server1 $S1 "Router stats LAN1'den" 192.168.101.251 8404 closed

# NAT: Server1 (LAN1) ve Client1 (LAN2) internete HTTPS ile cikabiliyor mu?
if ssh $SSH_OPTS "a19admin@${S1}" "curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://ubuntu.com/" | grep -qE '^(200|301|302)$'; then
    obs=open; else obs=closed; fi
res=PASS; [ "$obs" = open ] || res=FAIL; [ "$res" = PASS ] && PASS=$((PASS+1)) || FAIL=$((FAIL+1))
echo "$(date -u +%FT%TZ),server1,NAT HTTPS cikisi,ubuntu.com:443,open,${obs},${res}" | tee -a "$OUT"

if ssh $SSH_OPTS "a19admin@${C1}" "curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://ubuntu.com/" | grep -qE '^(200|301|302)$'; then
    obs=open; else obs=closed; fi
res=PASS; [ "$obs" = open ] || res=FAIL; [ "$res" = PASS ] && PASS=$((PASS+1)) || FAIL=$((FAIL+1))
echo "$(date -u +%FT%TZ),client1,NAT HTTPS cikisi,ubuntu.com:443,open,${obs},${res}" | tee -a "$OUT"

# Policy ve log kanitlari
nft list ruleset > "${RESULTS_DIR}/nft_ruleset.txt"
journalctl -k --since "-10 min" --no-pager | grep -E "NFT-(INPUT|FORWARD|WAN)" | tail -n 20 > "${RESULTS_DIR}/nft_drop_log_sample.txt" || true
grep -c "policy drop" "${RESULTS_DIR}/nft_ruleset.txt" | xargs -I{} echo "policy drop zincir sayisi: {}"
echo "Loglanan drop ornek satir sayisi: $(wc -l < "${RESULTS_DIR}/nft_drop_log_sample.txt")"
echo "[SONUC] PASS=$PASS FAIL=$FAIL"
[ "$FAIL" -eq 0 ]
