#!/usr/bin/env bash
# Calistirilacagi Makine: Router
# Amac: Bir backend kapatildiginda HAProxy saglik kontrolunun tepki surelerini (ms) olcmek:
#   servis durdurma -> ilk basarisiz kontrol -> DOWN -> trafigin digerine akmasi -> yeniden baslatma -> UP -> trafige geri donus
#   Test sirasinda 20 ms aralikla surekli HTTP istegi gonderilir; hatali yanitlar sayilir.
# Kullanim: sudo run_failure_test.sh [tekrar_sayisi]
set -euo pipefail

REPEATS="${1:-5}"
SSH_USER="${SSH_USER:-a19admin}"
SSH_KEY="${SSH_KEY:-/root/.ssh/a19_ed25519}"
RESULTS_DIR="${RESULTS_DIR:-/opt/a19-router/results}"
OUT_CSV="${RESULTS_DIR}/failure_recovery_tests.csv"
LOG_FILE="${RESULTS_DIR}/failure_recovery_tests.log"
mkdir -p "$RESULTS_DIR"

/usr/local/bin/set_algorithm.sh roundrobin >/dev/null
sleep 3

python3 - "$REPEATS" "$SSH_USER" "$SSH_KEY" "$OUT_CSV" "$LOG_FILE" <<'PYEOF'
import csv, json, os, subprocess, sys, threading, time, urllib.request
from datetime import datetime, timezone

repeats, user, key, out_csv, log_file = int(sys.argv[1]), *sys.argv[2:]
SERVERS = [("Server1", "192.168.101.5", "server1"), ("Server2", "192.168.101.6", "server2")]
STATS = "http://127.0.0.1:8404/stats;csv"
cols = ["timestamp", "target", "repeat", "inter_ms", "fall", "rise",
        "first_fail_check_ms", "haproxy_down_ms", "last_hit_failed_server_ms", "failover_complete_ms",
        "requests_during_outage", "failed_requests_during_outage",
        "restart_cmd_ms", "haproxy_up_ms", "first_hit_recovered_server_ms", "recovery_ok"]
new = not os.path.exists(out_csv)
fcsv = open(out_csv, "a", newline="", encoding="utf-8"); w = csv.writer(fcsv)
if new: w.writerow(cols)
flog = open(log_file, "a", encoding="utf-8")

def log(m):
    line = f"{datetime.now(timezone.utc).isoformat()} {m}"; print(line); flog.write(line + "\n"); flog.flush()

def now(): return time.monotonic() * 1000.0

def hstat(sv):
    with urllib.request.urlopen(STATS, timeout=1) as r:
        lines = r.read().decode().splitlines()
    hdr = lines[0].lstrip("# ").split(",")
    for l in lines[1:]:
        row = dict(zip(hdr, l.split(",")))
        if row.get("pxname") == "app_backends" and row.get("svname") == sv:
            return row["status"], int(row.get("chkfail") or 0)
    return "UNKNOWN", 0

def ssh(ip, cmd):
    subprocess.run(["ssh", "-i", key, "-o", "StrictHostKeyChecking=no", "-o", "BatchMode=yes", f"{user}@{ip}", cmd], check=True)

class Traffic(threading.Thread):
    """20 ms aralikla /info istegi; (t_ms, ok, server) kaydeder."""
    def __init__(self):
        super().__init__(daemon=True); self.events = []; self.stop = False
    def run(self):
        while not self.stop:
            t = now()
            try:
                req = urllib.request.Request("http://127.0.0.1/info", headers={"Connection": "close"})
                with urllib.request.urlopen(req, timeout=2) as r:
                    srv = r.headers.get("X-Backend-Server", ""); ok = r.status == 200
            except Exception:
                srv, ok = "", False
            self.events.append((t, ok, srv))
            time.sleep(0.02)

for rep in range(1, repeats + 1):
    for name, ip, sv in SERVERS:
        st, _ = hstat(sv)
        if st != "UP":
            log(f"[{name}] baslangicta UP degil ({st}); bekleniyor"); time.sleep(5)
        tr = Traffic(); tr.start(); time.sleep(1.0)
        _, chk0 = hstat(sv)
        ssh(ip, "sudo systemctl stop a19-backend.service")
        t0 = now()  # systemctl stop dondu: surec sonlandi
        log(f"[{name} r{rep}] servis durduruldu t0")
        first_fail = down = None
        while now() - t0 < 15000:
            st, chk = hstat(sv); t = now() - t0
            if first_fail is None and chk > chk0: first_fail = t
            if st.startswith("DOWN"):
                down = t; break
            time.sleep(0.02)
        time.sleep(2.0)
        ev = [(t - t0, ok, s) for (t, ok, s) in tr.events if t >= t0]
        last_hit = max([t for t, ok, s in ev if s == name], default=0.0)
        bad = [t for t, ok, s in ev if not ok]
        failover_complete = max([last_hit] + bad) if ev else None
        n_out = len([1 for t, ok, s in ev if t <= (down or 0) + 2000])
        n_bad = len(bad)
        log(f"[{name} r{rep}] ilk_hata={first_fail}ms DOWN={down}ms son_hit={last_hit:.0f}ms basarisiz={n_bad}")
        # Kurtarma
        ssh(ip, "sudo systemctl start a19-backend.service")
        t1 = now(); up = None
        while now() - t1 < 30000:
            st, _ = hstat(sv)
            if st == "UP":
                up = now() - t1; break
            time.sleep(0.02)
        time.sleep(1.5)
        tr.stop = True; tr.join()
        first_back = min([t - t1 for (t, ok, s) in tr.events if t >= t1 and s == name], default=None)
        log(f"[{name} r{rep}] UP={up}ms ilk_geri_donus_istegi={first_back}ms")
        w.writerow([datetime.now(timezone.utc).isoformat(), name, rep, 1000, 2, 2,
                    round(first_fail, 1) if first_fail is not None else "",
                    round(down, 1) if down is not None else "",
                    round(last_hit, 1), round(failover_complete, 1) if failover_complete is not None else "",
                    n_out, n_bad, 0, round(up, 1) if up is not None else "",
                    round(first_back, 1) if first_back is not None else "", up is not None])
        fcsv.flush()
        time.sleep(3)
log("[OK] Saglik kontrolu testleri tamamlandi")
PYEOF
echo "[OK] Sonuclar: $OUT_CSV"
