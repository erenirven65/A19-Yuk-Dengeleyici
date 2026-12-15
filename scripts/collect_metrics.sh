#!/usr/bin/env bash
# Calistirilacagi Makine: Server1 veya Server2 (veya Router uzerinden SSH ile)
# Amac: strace, perf, /proc ve systemd/journalctl gercek sistem verilerini toplamak.
set -euo pipefail

OUT_DIR="${1:-/tmp/a19-os-metrics}"
mkdir -p "$OUT_DIR"
HOST_TAG="$(hostname)"

echo "=== [$HOST_TAG] systemd bilgileri ==="
systemctl status a19-backend.service --no-pager > "${OUT_DIR}/${HOST_TAG}_systemd_status.txt" || true
systemctl show a19-backend.service -p User -p Group -p MemoryMax -p CPUQuotaPerSecUSec -p NoNewPrivileges -p ProtectSystem -p PrivateTmp -p MainPID > "${OUT_DIR}/${HOST_TAG}_systemd_show.txt"
journalctl -u a19-backend.service -n 80 --no-pager > "${OUT_DIR}/${HOST_TAG}_journalctl.txt" || true

echo "=== [$HOST_TAG] /proc incelemesi ==="
MAIN_PID=$(systemctl show a19-backend.service -p MainPID --value)
cat /proc/loadavg > "${OUT_DIR}/${HOST_TAG}_proc_loadavg.txt"
head -n 25 /proc/meminfo > "${OUT_DIR}/${HOST_TAG}_proc_meminfo.txt"
head -n 10 /proc/stat > "${OUT_DIR}/${HOST_TAG}_proc_stat.txt"
if [ -n "$MAIN_PID" ] && [ "$MAIN_PID" != "0" ] && [ -d "/proc/$MAIN_PID" ]; then
    cat "/proc/${MAIN_PID}/status" > "${OUT_DIR}/${HOST_TAG}_proc_pid_status.txt"
    ls -la "/proc/${MAIN_PID}/fd" > "${OUT_DIR}/${HOST_TAG}_proc_pid_fd.txt" 2>&1 || true
    cat "/proc/${MAIN_PID}/limits" > "${OUT_DIR}/${HOST_TAG}_proc_pid_limits.txt" 2>&1 || true
    cat "/proc/${MAIN_PID}/cgroup" > "${OUT_DIR}/${HOST_TAG}_proc_pid_cgroup.txt" 2>&1 || true
fi

echo "=== [$HOST_TAG] strace canli istek izleme ==="
if [ -n "$MAIN_PID" ] && [ "$MAIN_PID" != "0" ]; then
    timeout 6 strace -f -p "$MAIN_PID" -e trace=network,desc,process,epoll_wait,epoll_ctl,read,write,openat,close,accept,accept4,sendto,recvfrom \
        -o "${OUT_DIR}/${HOST_TAG}_strace_live.txt" 2>&1 &
    STRACE_PID=$!
    sleep 1
    BIND_IP=$(ip -o addr show | awk '/192\.168\.101\./ {split($4,a,"/"); print a[1]}' | head -n1)
    for _ in 1 2 3 4 5; do
        curl -s "http://${BIND_IP:-127.0.0.1}:8000/api/test" >/dev/null || true
    done
    wait $STRACE_PID || true
fi

echo "=== [$HOST_TAG] strace baslangic (socket/bind/listen/epoll_create1) ==="
timeout 5 strace -f -e trace=socket,bind,listen,accept,accept4,epoll_create1,epoll_wait,read,write,sendto,recvfrom,openat,close \
    -o "${OUT_DIR}/${HOST_TAG}_strace_startup.txt" \
    /opt/a19-backend/venv/bin/python -c "
import socket, selectors, threading, time
sel = selectors.EpollSelector()
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(('127.0.0.1', 18089))
srv.listen(5)
sel.register(srv, selectors.EVENT_READ)
def client():
    time.sleep(0.1)
    c = socket.create_connection(('127.0.0.1', 18089))
    c.sendall(b'GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n')
    c.recv(1024)
    c.close()
t = threading.Thread(target=client); t.start()
events = sel.select(timeout=2)
conn, _ = srv.accept()
conn.recv(1024)
conn.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK')
conn.close(); srv.close(); sel.close(); t.join()
" 2>&1 || true

echo "=== [$HOST_TAG] perf incelemesi ==="
if command -v perf >/dev/null 2>&1; then
    {
        perf stat -e task-clock,context-switches,cpu-migrations,page-faults -- sleep 1
    } > "${OUT_DIR}/${HOST_TAG}_perf_stat.txt" 2>&1 || echo "perf erisimi/destegi sinirli (VirtualBox sanallastirma)." > "${OUT_DIR}/${HOST_TAG}_perf_stat.txt"
else
    echo "perf araci bulunamadi." > "${OUT_DIR}/${HOST_TAG}_perf_stat.txt"
fi

echo "[OK] OS metrikleri kaydedildi: $OUT_DIR"
