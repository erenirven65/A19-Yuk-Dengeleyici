# Kurulum Kılavuzu (KURULUM.md)

## 1. Ana Bilgisayar (Windows 11) Hazırlığı

1. `scripts/install_virtualbox.ps1` betiğini çalıştırarak VirtualBox ve donanım sanallaştırma desteğini kontrol edin.
2. `scripts/download_iso.ps1` ile resmi Ubuntu Server 24.04.5 ISO'sunu indirin ve SHA256 doğrulamasını tamamlayın. Windows 11 ISO'sunu Microsoft'un resmi sayfasından indirip `D:\A19-ISOs\Win11.iso` olarak kaydedin.
3. `scripts/create_vms.ps1` ile 5 sanal makineyi (`D:\A19-VMs`) oluşturun.
4. `scripts/configure_network.ps1` ile `NAT`, `LAN1` ve `LAN2` sanal ağlarını bağlayın.

## 2. Ubuntu VM Kurulumları ve Servis Dağıtımı

> **Bellek Yönetimi Notu (16 GB Host):** Sanal makineleri kurarken her seferinde yalnızca bir VM çalıştırın. Test aşamasında Client2 kapalıyken `Router + Server1 + Server2 + Client1`, Client2 testlerinde ise Client1 kapalıyken `Router + Server1 + Server2 + Client2` grubunu headless modda kullanın.

- `Router` üzerinde: `install_router.sh`, `configure_firewall.sh`, `configure_haproxy.sh`
- `Server1` üzerinde: `install_server1.sh`
- `Server2` üzerinde: `install_server2.sh`
- `Client1` üzerinde: `install_client1.sh`

## 3. Algoritma Değiştirme

Router üzerinde tek komutla algoritma değiştirilir ve `haproxy -c -f` doğrulaması sonrası güvenli `reload` yapılır:

```bash
./set_algorithm.sh roundrobin
./set_algorithm.sh leastconn
./set_algorithm.sh weighted
```
