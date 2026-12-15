#!/usr/bin/env bash
# Calistirilacagi Makine: Router (run_benchmark.sh ve run_network_test.sh tarafindan "source" edilir)
# Amac: Tek bir wrk olcumu calistirmak, HAProxy sayaclari ve backend /api/metrics ile birlikte CSV satiri uretmek.

CLIENT1_IP="${CLIENT1_IP:-192.168.102.5}"
SERVER1_IP="${SERVER1_IP:-192.168.101.5}"
SERVER2_IP="${SERVER2_IP:-192.168.101.6}"
SSH_USER="${SSH_USER:-a19admin}"
SSH_KEY="${SSH_KEY:-/root/.ssh/a19_ed25519}"
TARGET_URL="${TARGET_URL:-http://192.168.102.251/api/work?iterations=20000}"
DURATION="${DURATION:-10s}"
THREADS="${THREADS:-2}"
CONNS="${CONNS:-16}"
RESULTS_DIR="${RESULTS_DIR:-/opt/a19-router/results}"
SSH_OPTS="-i ${SSH_KEY} -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5"
RAW_HEADER="timestamp,condition,algorithm,repeat,avg_latency_ms,p50_latency_ms,p95_latency_ms,p99_latency_ms,max_latency_ms,rps,total_requests,failed_requests,non2xx,socket_errors,s1_cpu_pct,s2_cpu_pct,s1_mem_pct,s2_mem_pct,router_cpu_pct,s1_hits,s2_hits"

mkdir -p "$RESULTS_DIR/wrk_raw"

haproxy_stot() {
    # HAProxy stats CSV'den sunucu basina toplam oturum (stot); saglik kontrolleri dahil DEGILDIR.
    curl -s --max-time 2 "http://127.0.0.1:8404/stats;csv" \
        | awk -F, -v sv="$1" '$1=="app_backends" && $2==sv {print $8; found=1} END {if(!found) print 0}'
}

backend_metrics() {
    curl -s --max-time 2 "http://$1:8000/api/metrics" || echo '{}'
}

router_cpu_ticks() {
    awk '/^cpu /{idle=$5+$6; total=0; for(i=2;i<=NF;i++) total+=$i; print total, idle}' /proc/stat
}

# run_one <condition> <algorithm> <repeat> <raw_csv>
run_one() {
    local condition="$1" algo="$2" rep="$3" raw_csv="$4"
    local tag="${condition}_${algo}_r${rep}"

    local s1b s2b h1b h2b cpu_b
    s1b=$(backend_metrics "$SERVER1_IP"); s2b=$(backend_metrics "$SERVER2_IP")
    h1b=$(haproxy_stot server1); h2b=$(haproxy_stot server2)
    cpu_b=$(router_cpu_ticks)

    local out
    out=$(ssh $SSH_OPTS "${SSH_USER}@${CLIENT1_IP}" \
        "wrk -t${THREADS} -c${CONNS} -d${DURATION} --timeout 5s --latency -s /opt/a19-tests/wrk_report.lua '${TARGET_URL}'" 2>&1 || true)
    printf '%s\n' "$out" > "$RESULTS_DIR/wrk_raw/${tag}.txt"

    local s1a s2a h1a h2a cpu_a
    s1a=$(backend_metrics "$SERVER1_IP"); s2a=$(backend_metrics "$SERVER2_IP")
    h1a=$(haproxy_stot server1); h2a=$(haproxy_stot server2)
    cpu_a=$(router_cpu_ticks)

    python3 - "$condition" "$algo" "$rep" "$raw_csv" "$out" "$s1b" "$s1a" "$s2b" "$s2a" \
        "$h1b" "$h1a" "$h2b" "$h2a" "$cpu_b" "$cpu_a" <<'PYEOF'
import sys, re, json
from datetime import datetime, timezone
(cond, algo, rep, raw_csv, out, s1b, s1a, s2b, s2a,
 h1b, h1a, h2b, h2a, cpu_b, cpu_a) = sys.argv[1:]

def jl(s):
    try:
        return json.loads(s)
    except Exception:
        return {}

st = re.search(r"A19STATS mean_ms=([\d.]+) p50_ms=([\d.]+) p95_ms=([\d.]+) p99_ms=([\d.]+) max_ms=([\d.]+) requests=(\d+) duration_us=(\d+)", out)
er = re.search(r"A19ERRORS connect=(\d+) read=(\d+) write=(\d+) status=(\d+) timeout=(\d+)", out)
if st:
    mean, p50, p95, p99, mx = (float(x) for x in st.groups()[:5])
    total = int(st.group(6)); dur_s = int(st.group(7)) / 1e6
    rps = total / dur_s if dur_s > 0 else 0.0
else:
    mean = p50 = p95 = p99 = mx = rps = 0.0; total = 0
if er:
    connect, read, write, status, timeout = (int(x) for x in er.groups())
else:
    connect = read = write = status = timeout = 0
sock = connect + read + write + timeout
failed = status + sock

a1, a2 = jl(s1a), jl(s2a)
def toi(x):
    try: return int(x)
    except Exception: return 0
hits1 = max(0, toi(h1a) - toi(h1b)); hits2 = max(0, toi(h2a) - toi(h2b))
tb, ib = (int(x) for x in cpu_b.split()); ta, ia = (int(x) for x in cpu_a.split())
rcpu = round(100.0 * ((ta - tb) - (ia - ib)) / (ta - tb), 2) if ta > tb else 0.0
s1cpu = a1.get("cpu_percent", "") if a1 else ""
s2cpu = a2.get("cpu_percent", "") if a2 else ""
s1mem = a1.get("memory_percent", "") if a1 else ""
s2mem = a2.get("memory_percent", "") if a2 else ""
row = [datetime.now(timezone.utc).isoformat(), cond, algo, rep,
       f"{mean:.3f}", f"{p50:.3f}", f"{p95:.3f}", f"{p99:.3f}", f"{mx:.3f}",
       f"{rps:.2f}", str(total), str(failed), str(status), str(sock),
       str(s1cpu), str(s2cpu), str(s1mem), str(s2mem), str(rcpu), str(hits1), str(hits2)]
with open(raw_csv, "a", encoding="utf-8") as f:
    f.write(",".join(row) + "\n")
print(f"  -> {cond} {algo} r{rep}: avg={mean:.1f}ms p95={p95:.1f}ms p99={p99:.1f}ms rps={rps:.1f} fail={failed} s1={hits1} s2={hits2}")
PYEOF
}

# summarize <raw_csv> <summary_csv>
summarize() {
    python3 - "$1" "$2" <<'PYEOF'
import csv, math, sys
from collections import OrderedDict
raw, summ = sys.argv[1], sys.argv[2]
groups = OrderedDict()
with open(raw, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        groups.setdefault((r["condition"], r["algorithm"]), []).append(r)
def ms(vals):
    vals = [float(v) for v in vals if v not in ("", None)]
    if not vals: return "", ""
    n = len(vals); m = sum(vals) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1)) if n > 1 else 0.0
    return round(m, 3), round(sd, 3)
metrics = ["avg_latency_ms", "p50_latency_ms", "p95_latency_ms", "p99_latency_ms", "rps",
           "s1_cpu_pct", "s2_cpu_pct", "s1_mem_pct", "s2_mem_pct", "router_cpu_pct", "s1_hits", "s2_hits"]
cols = ["condition", "algorithm", "repeats"]
for m in metrics: cols += [m + "_mean", m + "_std"]
cols += ["total_requests_sum", "failed_requests_sum", "error_rate_pct", "s1_share_pct"]
with open(summ, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(cols)
    for (c, a), rows in groups.items():
        line = [c, a, len(rows)]
        for m in metrics: line += list(ms([r[m] for r in rows]))
        tot = sum(int(r["total_requests"]) for r in rows)
        fail = sum(int(r["failed_requests"]) for r in rows)
        h1 = sum(int(r["s1_hits"]) for r in rows); h2 = sum(int(r["s2_hits"]) for r in rows)
        line += [tot, fail, round(100.0 * fail / tot, 3) if tot else "",
                 round(100.0 * h1 / (h1 + h2), 2) if (h1 + h2) else ""]
        w.writerow(line)
print("[OK] Ozet:", summ)
PYEOF
}
