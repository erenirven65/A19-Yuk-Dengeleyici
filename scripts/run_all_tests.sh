#!/usr/bin/env bash
# Calistirilacagi Makine: Router (Tum test surecini tek komutla baslatir)
# Kullanim: sudo ./run_all_tests.sh
set -euo pipefail

echo "=================================================="
echo " A19 - YUK DENGELEYICI TAM OTOMATIK TEST SUITE"
echo "=================================================="

/usr/local/bin/verify_project.sh
/usr/local/bin/test_firewall.sh
/usr/local/bin/run_benchmark.sh
/usr/local/bin/run_failure_test.sh
/usr/local/bin/run_network_test.sh

# OS mekanizmalari (strace, perf, /proc) Server1 ve Server2'den topla
SSH_OPTS="-i /root/.ssh/a19_ed25519 -o StrictHostKeyChecking=no -o BatchMode=yes"
mkdir -p /opt/a19-router/results/os_metrics
ssh $SSH_OPTS a19admin@192.168.101.5 "sudo /usr/local/bin/collect_metrics.sh /tmp/a19-os-metrics"
scp $SSH_OPTS -r a19admin@192.168.101.5:/tmp/a19-os-metrics/* /opt/a19-router/results/os_metrics/
ssh $SSH_OPTS a19admin@192.168.101.6 "sudo /usr/local/bin/collect_metrics.sh /tmp/a19-os-metrics"
scp $SSH_OPTS -r a19admin@192.168.101.6:/tmp/a19-os-metrics/* /opt/a19-router/results/os_metrics/

echo "[OK] Tum otomatik testler ve metrik toplama tamamlandi!"
