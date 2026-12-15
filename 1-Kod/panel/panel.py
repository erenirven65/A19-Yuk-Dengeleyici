"""
A19 - Yuk Dengeleyici Yonetim ve Izleme Web Paneli
Router uzerinde yalnizca yerel test aginda (192.168.102.251:8080 / 127.0.0.1:8080) calisir.
HAProxy istatistikleri, backend metrikleri ve gercek benchmark CSV verilerini sunar.
"""

from __future__ import annotations

import csv
import json
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

HAPROXY_STATS_CSV_URL = "http://127.0.0.1:8404/stats;csv"
HAPROXY_ACTIVE_ALGO_FILE = Path("/etc/haproxy/active_algorithm.txt")
RESULTS_DIR = Path("/opt/a19-router/results")

BACKENDS = {
    "server1": "http://192.168.101.5:8000",
    "server2": "http://192.168.101.6:8000",
}


def fetch_json(url: str, timeout: float = 1.5) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"status": "DOWN", "error": str(exc)}


def fetch_haproxy_stats() -> dict[str, Any]:
    data: dict[str, Any] = {"servers": {}, "frontend_req_tot": 0}
    try:
        with urllib.request.urlopen(HAPROXY_STATS_CSV_URL, timeout=1.5) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        lines = [line.lstrip("# ") for line in text.splitlines() if line.strip()]
        reader = csv.DictReader(lines)
        for row in reader:
            px = row.get("pxname", "")
            sv = row.get("svname", "")
            if px == "http_front" and sv == "FRONTEND":
                data["frontend_req_tot"] = int(row.get("req_tot") or 0)
            elif px == "app_backends" and sv in ("server1", "server2"):
                data["servers"][sv] = {
                    "status": row.get("status", "UNKNOWN"),
                    "stot": int(row.get("stot") or 0),
                    "scur": int(row.get("scur") or 0),
                    "eresp": int(row.get("eresp") or 0),
                    "econ": int(row.get("econ") or 0),
                    "weight": int(row.get("weight") or 0),
                    "chkfail": int(row.get("chkfail") or 0),
                }
    except Exception as exc:
        data["error"] = str(exc)
    return data


def read_benchmark_summary() -> list[dict[str, Any]]:
    summary_csv = RESULTS_DIR / "benchmark_summary.csv"
    if not summary_csv.exists():
        return []
    rows: list[dict[str, Any]] = []
    with summary_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def get_dashboard_payload() -> dict[str, Any]:
    algo = "unknown"
    if HAPROXY_ACTIVE_ALGO_FILE.exists():
        algo = HAPROXY_ACTIVE_ALGO_FILE.read_text(encoding="utf-8").strip()

    s1_info = fetch_json(f"{BACKENDS['server1']}/info")
    s1_met = fetch_json(f"{BACKENDS['server1']}/api/metrics")
    s2_info = fetch_json(f"{BACKENDS['server2']}/info")
    s2_met = fetch_json(f"{BACKENDS['server2']}/api/metrics")
    hap = fetch_haproxy_stats()
    bench = read_benchmark_summary()

    return {
        "active_algorithm": algo,
        "haproxy": hap,
        "servers": {
            "server1": {"info": s1_info, "metrics": s1_met},
            "server2": {"info": s2_info, "metrics": s2_met},
        },
        "benchmark_summary": bench,
    }


HTML_PAGE = """<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>A19 Yuk Dengeleyici Yonetim Paneli</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }
    h1 { margin: 0 0 6px; font-size: 22px; }
    .sub { color: #94a3b8; margin-bottom: 20px; font-size: 13px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 20px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; }
    .label { color: #94a3b8; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }
    .val { font-size: 24px; font-weight: 700; margin-top: 6px; }
    .up { color: #4ade80; }
    .down { color: #f87171; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }
    th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #334155; }
    th { color: #94a3b8; font-weight: 600; }
  </style>
</head>
<body>
  <h1>A19 - Yuk Dengeleyici Izleme Paneli</h1>
  <div class="sub">Yalnizca yerel test agi (192.168.102.251:8080) | Gercek zamanli HAProxy, /proc ve olcum verileri</div>
  <div class="grid" id="cards"></div>
  <div class="card">
    <div class="label">Benchmark Ozeti (Gercek CSV Verileri)</div>
    <table id="bench"><thead><tr><th>Kosul</th><th>Algoritma</th><th>Ort. Gecikme (ms)</th><th>p95 (ms)</th><th>p99 (ms)</th><th>Istek/sn</th><th>Hata</th></tr></thead><tbody></tbody></table>
  </div>
<script>
async function refresh() {
  const res = await fetch('/api/dashboard');
  const d = await res.json();
  const s1h = (d.haproxy.servers && d.haproxy.servers.server1) || {};
  const s2h = (d.haproxy.servers && d.haproxy.servers.server2) || {};
  const s1m = d.servers.server1.metrics || {};
  const s2m = d.servers.server2.metrics || {};
  const tot = (s1h.stot || 0) + (s2h.stot || 0);
  const s1pct = tot ? ((s1h.stot || 0) * 100 / tot).toFixed(1) : '0.0';
  const s2pct = tot ? ((s2h.stot || 0) * 100 / tot).toFixed(1) : '0.0';
  const errs = (s1h.eresp || 0) + (s1h.econ || 0) + (s2h.eresp || 0) + (s2h.econ || 0);
  const latest = d.benchmark_summary.length ? d.benchmark_summary[d.benchmark_summary.length - 1] : {};
  document.getElementById('cards').innerHTML = `
    <div class="card"><div class="label">Aktif Algoritma</div><div class="val">${d.active_algorithm}</div></div>
    <div class="card"><div class="label">Server1 Durumu</div><div class="val ${(s1h.status||'').startsWith('UP')?'up':'down'}">${s1h.status||'DOWN'}</div><div>Istek: ${s1h.stot||0} (${s1pct}%) | CPU: ${s1m.cpu_percent??'-'}% | RAM: ${s1m.memory_percent??'-'}%</div></div>
    <div class="card"><div class="label">Server2 Durumu</div><div class="val ${(s2h.status||'').startsWith('UP')?'up':'down'}">${s2h.status||'DOWN'}</div><div>Istek: ${s2h.stot||0} (${s2pct}%) | CPU: ${s2m.cpu_percent??'-'}% | RAM: ${s2m.memory_percent??'-'}%</div></div>
    <div class="card"><div class="label">Toplam Istek / Hata</div><div class="val">${d.haproxy.frontend_req_tot || tot} / ${errs}</div><div>Son olcum (${latest.condition||'-'}/${latest.algorithm||'-'}): Ort ${latest.avg_latency_ms_mean || '-'} ms | p99 ${latest.p99_latency_ms_mean || '-'} ms</div></div>
  `;
  const tbody = document.querySelector('#bench tbody');
  tbody.innerHTML = d.benchmark_summary.map(r =>
    `<tr><td>${r.condition||''}</td><td>${r.algorithm||''}</td><td>${r.avg_latency_ms_mean||''} &plusmn; ${r.avg_latency_ms_std||''}</td><td>${r.p95_latency_ms_mean||''}</td><td>${r.p99_latency_ms_mean||''} &plusmn; ${r.p99_latency_ms_std||''}</td><td>${r.rps_mean||''}</td><td>${r.failed_requests_sum||0} (S1 pay: %${r.s1_share_pct||'-'})</td></tr>`
  ).join('');
}
refresh();
setInterval(refresh, 3000);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/api/dashboard":
            payload = json.dumps(get_dashboard_payload()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        body = HTML_PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    server.serve_forever()
