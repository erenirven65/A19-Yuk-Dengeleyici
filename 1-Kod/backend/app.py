"""
A19 - Yuk Dengeleyici Backend Uygulamasi (FastAPI + Uvicorn)
Server1 ve Server2 uzerinde ayni kod calisir; ortam degiskenleri ile kimlik belirlenir.
"""

from __future__ import annotations

import hashlib
import logging
import os
import socket
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

APP_START_TIME = time.monotonic()
SERVER_NAME = os.getenv("SERVER_NAME", socket.gethostname())
SERVER_ID = os.getenv("SERVER_ID", SERVER_NAME.lower())
WORK_TOKEN = os.getenv("A19_WORK_TOKEN", "a19-test-work-token")
LOG_DIR = Path(os.getenv("A19_LOG_DIR", "/var/log/a19-backend"))
LOG_FILE = LOG_DIR / "backend.log"
ALLOWED_TEST_PREFIXES = ("127.0.0.1", "192.168.101.", "192.168.102.")

# Thread-safe counters
_lock = threading.Lock()
_total_requests = 0
_endpoint_counts: dict[str, int] = {
    "/health": 0,
    "/info": 0,
    "/api/test": 0,
    "/api/work": 0,
    "/api/metrics": 0,
}
_active_requests = 0


def _setup_logger() -> logging.Logger:
    logger = logging.getLogger("a19.backend")
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s server=%(server)s %(message)s"
    )

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        logger.warning("Log file init fallback (%s): %s", LOG_FILE, exc, extra={"server": SERVER_NAME})

    return logger


logger = _setup_logger()


class ServerFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.server = SERVER_NAME
        return True


logger.addFilter(ServerFilter())

app = FastAPI(
    title="A19 Load Balancer Backend",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
)


def _read_proc_meminfo() -> dict[str, int]:
    info: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            parts = line.split(":")
            if len(parts) == 2:
                val = parts[1].strip().split()[0]
                info[parts[0].strip()] = int(val)
    except OSError:
        pass
    return info


def _read_proc_self_rss_kb() -> int:
    try:
        for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return 0


def _read_loadavg() -> list[float]:
    try:
        parts = Path("/proc/loadavg").read_text(encoding="utf-8").split()
        return [float(parts[0]), float(parts[1]), float(parts[2])]
    except (OSError, ValueError, IndexError):
        return [0.0, 0.0, 0.0]


def _read_proc_cpu_times() -> tuple[int, int]:
    try:
        line = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0]
        fields = [int(x) for x in line.split()[1:]]
        idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
        total = sum(fields)
        return total, idle
    except (OSError, ValueError, IndexError):
        return 0, 0


_last_cpu_total, _last_cpu_idle = _read_proc_cpu_times()


def _sample_cpu_percent() -> float:
    global _last_cpu_total, _last_cpu_idle
    total, idle = _read_proc_cpu_times()
    dt = total - _last_cpu_total
    di = idle - _last_cpu_idle
    _last_cpu_total, _last_cpu_idle = total, idle
    if dt <= 0:
        return 0.0
    return round(100.0 * (dt - di) / dt, 2)


@app.middleware("http")
async def track_requests(request: Request, call_next: Any):
    global _total_requests, _active_requests
    t0 = time.perf_counter()
    path = request.url.path
    with _lock:
        _total_requests += 1
        _active_requests += 1
        if path in _endpoint_counts:
            _endpoint_counts[path] += 1
    try:
        response = await call_next(request)
    finally:
        with _lock:
            _active_requests = max(0, _active_requests - 1)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    response.headers["X-Backend-Server"] = SERVER_NAME
    response.headers["X-Backend-Hostname"] = socket.gethostname()
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response


@app.get("/health")
def health() -> JSONResponse:
    uptime = round(time.monotonic() - APP_START_TIME, 2)
    return JSONResponse(
        content={
            "status": "healthy",
            "server": SERVER_NAME,
            "server_id": SERVER_ID,
            "hostname": socket.gethostname(),
            "uptime_sec": uptime,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


@app.get("/info")
def info() -> dict[str, Any]:
    with _lock:
        total = _total_requests
        active = _active_requests
        counts = dict(_endpoint_counts)
    return {
        "hostname": socket.gethostname(),
        "server_name": SERVER_NAME,
        "server_id": SERVER_ID,
        "request_count": total,
        "active_requests": active,
        "endpoint_counts": counts,
        "status": "UP",
        "pid": os.getpid(),
        "uptime_sec": round(time.monotonic() - APP_START_TIME, 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/test")
def api_test() -> dict[str, Any]:
    with _lock:
        total = _total_requests
    return {
        "ok": True,
        "server": SERVER_NAME,
        "hostname": socket.gethostname(),
        "request_count": total,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/work")
def api_work(
    request: Request,
    iterations: int = Query(default=40000, ge=1000, le=300000),
    x_test_token: str | None = Header(default=None),
) -> dict[str, Any]:
    client_ip = request.client.host if request.client else ""
    if not client_ip.startswith(ALLOWED_TEST_PREFIXES):
        raise HTTPException(status_code=403, detail="Unauthorized network for /api/work")
    if x_test_token is not None and x_test_token != WORK_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid test token")

    t0 = time.perf_counter()
    digest = b"a19-load-balancer-seed"
    for _ in range(iterations):
        digest = hashlib.sha256(digest).digest()
    duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    with _lock:
        total = _total_requests
    logger.info("work iterations=%d duration_ms=%.3f client=%s", iterations, duration_ms, client_ip)
    return {
        "ok": True,
        "server": SERVER_NAME,
        "hostname": socket.gethostname(),
        "iterations": iterations,
        "work_duration_ms": duration_ms,
        "digest_prefix": digest.hex()[:12],
        "request_count": total,
    }


@app.get("/api/metrics")
def api_metrics() -> dict[str, Any]:
    mem = _read_proc_meminfo()
    total_kb = mem.get("MemTotal", 0)
    avail_kb = mem.get("MemAvailable", 0)
    used_kb = max(0, total_kb - avail_kb)
    mem_pct = round(100.0 * used_kb / total_kb, 2) if total_kb > 0 else 0.0
    cpu_pct = _sample_cpu_percent()
    load1, load5, load15 = _read_loadavg()
    with _lock:
        total = _total_requests
        active = _active_requests
        counts = dict(_endpoint_counts)

    return {
        "server": SERVER_NAME,
        "hostname": socket.gethostname(),
        "pid": os.getpid(),
        "uptime_sec": round(time.monotonic() - APP_START_TIME, 2),
        "request_count": total,
        "active_requests": active,
        "endpoint_counts": counts,
        "cpu_percent": cpu_pct,
        "memory_total_mb": round(total_kb / 1024.0, 2),
        "memory_used_mb": round(used_kb / 1024.0, 2),
        "memory_percent": mem_pct,
        "process_rss_mb": round(_read_proc_self_rss_kb() / 1024.0, 2),
        "loadavg": {"1m": load1, "5m": load5, "15m": load15},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
