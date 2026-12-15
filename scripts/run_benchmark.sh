#!/usr/bin/env bash
# Calistirilacagi Makine: Router (orkestrator; yuk Client1 uzerinde wrk ile uretilir)
# Amac: 3 algoritma x 4 kosul (normal, Server2 CPUQuota=%30, Server1 kapali, Server2 kapali)
#       icin en az 5 tekrarli GERCEK HTTP yuk testi; ham ve ozet CSV uretimi.
# Kullanim: sudo run_benchmark.sh [kosul ...]   (bos ise tum kosullar)
set -euo pipefail
source /usr/local/lib/a19/bench_lib.sh

REPEATS="${REPEATS:-5}"
RAW_CSV="${RESULTS_DIR}/benchmark_raw.csv"
SUMMARY_CSV="${RESULTS_DIR}/benchmark_summary.csv"
LOG="${RESULTS_DIR}/benchmark.log"
exec > >(tee -a "$LOG") 2>&1

[ -f "$RAW_CSV" ] || echo "$RAW_HEADER" > "$RAW_CSV"

restore_state() {
    ssh $SSH_OPTS "${SSH_USER}@${SERVER1_IP}" "sudo systemctl start a19-backend.service" || true
    ssh $SSH_OPTS "${SSH_USER}@${SERVER2_IP}" "sudo systemctl start a19-backend.service; sudo systemctl set-property --runtime a19-backend.service CPUQuota=30%" || true
}
trap restore_state EXIT

s2_quota() { ssh $SSH_OPTS "${SSH_USER}@${SERVER2_IP}" "sudo systemctl set-property --runtime a19-backend.service CPUQuota=$1"; }
svc() { ssh $SSH_OPTS "${SSH_USER}@$1" "sudo systemctl $2 a19-backend.service"; }

wait_haproxy() { # wait_haproxy <server> <UP|DOWN>
    for _ in $(seq 1 60); do
        st=$(curl -s "http://127.0.0.1:8404/stats;csv" | awk -F, -v sv="$1" '$1=="app_backends" && $2==sv {print $18}')
        [[ "$st" == "$2"* ]] && return 0
        sleep 0.5
    done
    echo "UYARI: $1 durumu $2 olmadi (son: $st)"
}

run_condition() {
    local condition="$1"
    echo "=== $(date -u +%FT%TZ) Kosul: $condition ==="
    for algo in roundrobin leastconn weighted; do
        /usr/local/bin/set_algorithm.sh "$algo" >/dev/null
        sleep 3
        # isinma (olcume dahil edilmez)
        ssh $SSH_OPTS "${SSH_USER}@${CLIENT1_IP}" "wrk -t1 -c4 -d2s '${TARGET_URL}' >/dev/null 2>&1" || true
        for rep in $(seq 1 "$REPEATS"); do
            run_one "$condition" "$algo" "$rep" "$RAW_CSV"
            sleep 1
        done
    done
}

CONDS=("$@")
[ ${#CONDS[@]} -eq 0 ] && CONDS=(normal cpuquota30 server1_down server2_down)

for c in "${CONDS[@]}"; do
    case "$c" in
        normal)       restore_state; s2_quota 100%; run_condition normal ;;
        cpuquota30)   restore_state; s2_quota 30%;  run_condition cpuquota30 ;;
        server1_down) restore_state; s2_quota 100%; svc "$SERVER1_IP" stop; wait_haproxy server1 DOWN
                      run_condition server1_down; svc "$SERVER1_IP" start; wait_haproxy server1 UP ;;
        server2_down) restore_state; s2_quota 100%; svc "$SERVER2_IP" stop; wait_haproxy server2 DOWN
                      run_condition server2_down; svc "$SERVER2_IP" start; wait_haproxy server2 UP ;;
        *) echo "Bilinmeyen kosul: $c"; exit 1 ;;
    esac
done

summarize "$RAW_CSV" "$SUMMARY_CSV"
echo "[OK] Benchmark tamamlandi."
