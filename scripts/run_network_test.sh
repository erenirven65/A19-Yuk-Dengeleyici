#!/usr/bin/env bash
# Calistirilacagi Makine: Router
# Amac: tc netem ile Router->LAN1 (backend) yonunde 0/50/100 ms gecikme ve %1 paket kaybi uygulayip
#       3 algoritmayi 5 tekrarla olcmek. Cikista cleanup.sh ile ag her zaman normale dondurulur.
set -euo pipefail
source /usr/local/lib/a19/bench_lib.sh

REPEATS="${REPEATS:-5}"
RAW_CSV="${RESULTS_DIR}/network_netem_raw.csv"
SUMMARY_CSV="${RESULTS_DIR}/network_netem_summary.csv"
LOG="${RESULTS_DIR}/network_netem.log"
LAN2_IF="$(ip -o -4 addr show | awk '/192\.168\.102\.251/ {print $2; exit}')"
LAN2_IF="${LAN2_IF:-enp0s9}"
exec > >(tee -a "$LOG") 2>&1

trap '/usr/local/bin/cleanup.sh >/dev/null 2>&1 || true' EXIT
[ -f "$RAW_CSV" ] || echo "$RAW_HEADER" > "$RAW_CSV"

# Normal kosul: her iki backend tam CPU (yalnizca ag etkisini izole etmek icin)
ssh $SSH_OPTS "${SSH_USER}@${SERVER2_IP}" "sudo systemctl set-property --runtime a19-backend.service CPUQuota=100%"

run_scenario() {
    local label="$1" netem_args="$2"
    /usr/local/bin/cleanup.sh >/dev/null
    [ -n "$netem_args" ] && tc qdisc add dev "$LAN2_IF" root netem $netem_args
    echo "=== $(date -u +%FT%TZ) netem: $label [$netem_args] on $LAN2_IF ==="
    tc qdisc show dev "$LAN2_IF"
    ssh $SSH_OPTS "${SSH_USER}@${CLIENT1_IP}" "ping -c 5 -q 192.168.102.251 | tail -n 1" || true
    for algo in roundrobin leastconn weighted; do
        /usr/local/bin/set_algorithm.sh "$algo" >/dev/null
        sleep 3
        for rep in $(seq 1 "$REPEATS"); do
            run_one "$label" "$algo" "$rep" "$RAW_CSV"
            sleep 1
        done
    done
}

run_scenario netem_none ""
run_scenario netem_delay50 "delay 50ms"
run_scenario netem_delay100 "delay 100ms"
run_scenario netem_loss1 "loss 1%"

/usr/local/bin/cleanup.sh
ssh $SSH_OPTS "${SSH_USER}@${SERVER2_IP}" "sudo systemctl set-property --runtime a19-backend.service CPUQuota=30%"
summarize "$RAW_CSV" "$SUMMARY_CSV"
echo "[OK] tc netem testleri tamamlandi, ag normale donduruldu."
