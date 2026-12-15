# A19 – Yük Dengeleyici: İki Sunucu, Üç Algoritma

Bitlis Eren Üniversitesi Bilgisayar Mühendisliği Bölümü **BMU1301 İşletim Sistemleri** dönem projesi kapsamında geliştirilen, **5 sanal makineden** oluşan gerçek ağ topolojisi üzerinde çalışan **HAProxy tabanlı yük dengeleme, performans analizi, hata toleransı ve işletim sistemi gözlemleme** sistemidir.

## Klasör Yapısı

- `1-Kod/` — Backend uygulaması (`FastAPI`), `systemd` servis/timer dosyaları, `HAProxy` profilleri, `nftables` güvenlik duvarı ve yönetim paneli
- `2-Rapor/` — Resmi BMU1301 şablonuna uygun `.docx` ve `.pdf` teknik rapor ile ölçüm grafikleri (`charts/`)
- `3-Sunum/` — 15 slaytlık PowerPoint sunumu (`.pptx`)
- `scripts/` — Windows ana bilgisayar (`.ps1`) ve Linux VM (`.sh`) kurulum, otomasyon, benchmark ve doğrulama betikleri
- `results/` — Gerçek testlerden elde edilen CSV ve analiz çıktıları
- `logs/` — Sağlık kontrolü, `strace`, `perf`, `/proc`, `systemd` ve yedekleme günlükleri
- `diagrams/` — Mimari ve ağ topolojisi şemaları
- `docs/` — Resmi rapor şablonu ve ek teknik belgeler

## Hızlı Başlangıç (Özet)

1. `scripts/install_virtualbox.ps1` ile sanallaştırma ve VirtualBox kurulumunu doğrulayın.
2. `scripts/download_iso.ps1` ile resmi Ubuntu 24.04.5 Server ISO'sunu indirin ve SHA256 doğrulamasını yapın; Windows 11 ISO'sunu `D:\A19-ISOs\Win11.iso` konumuna yerleştirin.
3. `scripts/create_vms.ps1` ve `scripts/configure_network.ps1` ile 5 sanal makineyi ve `NAT + LAN1 + LAN2` ağlarını kurun.
4. Router üzerinden `./run_all_tests.sh` ile doğrulama, performans (5 tekrarlı), hata kurtarma, `tc netem` ve OS metrik testlerini başlatın.

Detaylar için [KURULUM.md](KURULUM.md), [MIMARI.md](MIMARI.md) ve [TEST-KILAVUZU.md](TEST-KILAVUZU.md) dosyalarına bakın.
