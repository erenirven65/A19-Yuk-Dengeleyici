# Test Kılavuzu (TEST-KILAVUZU.md)

## Tek Komutla Tüm Linux Testleri (Router Üzerinden)

```bash
sudo /usr/local/bin/run_all_tests.sh
```

Bu komut sırasıyla şu adımları yürütür:

1. `verify_project.sh` — IP forwarding, `nftables` DROP politikası, HAProxy, backend `systemd` servisleri ve yedekleme/geri yükleme doğrulaması.
2. `run_benchmark.sh` — `roundrobin`, `leastconn` ve `weighted` algoritmalarını `normal_equal_cpu`, `cpuquota_30pct`, `server1_down` ve `server2_down` koşullarında **5'er tekrar** (`n=5`) ile `wrk` üzerinden ölçer.
3. `run_failure_test.sh` — `Server1` ve `Server2` kapatılıp tekrar açıldığında ilk başarısız kontrol, `DOWN` tespiti, failover ve kurtarma sürelerini milisaniye cinsinden `failure_recovery_tests.csv` dosyasına yazar.
4. `run_network_test.sh` — Router üzerinde `tc netem` ile normal, `50 ms` gecikme, `100 ms` gecikme ve `%1` paket kaybı senaryolarını test eder ve sonunda `cleanup.sh` ile ağı temizler.
5. `collect_metrics.sh` — `Server1` ve `Server2` üzerinde `strace`, `perf`, `/proc` ve `journalctl` verilerini toplar.

## Windows 11 (Client2) Testleri

`Client2` VM üzerinde PowerShell ile çalıştırılır:

```powershell
.\client2_windows_tests.ps1 -RouterIp 192.168.102.251 -MultiRequestCount 30
```
