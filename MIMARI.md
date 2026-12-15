# Mimari ve Ağ Topolojisi (MIMARI.md)

Sistem tam olarak **5 sanal makineden** oluşur; backend sunucuları yalnızca `LAN1` iç ağına, istemciler yalnızca `LAN2` iç ağına bağlıdır. İki ağ arasındaki tek yönlendirici `Router` makinesidir.

| Makine | İşletim Sistemi | Ağ Kartları ve IP Adresleri | Rol |
|---|---|---|---|
| **Router** | Ubuntu Server 24.04 LTS | Adaptör 1: NAT (DHCP)<br>Adaptör 2: `LAN1` (`192.168.101.251/24`)<br>Adaptör 3: `LAN2` (`192.168.102.251/24`) | IP forwarding, NAT, `nftables` (DROP), HAProxy, `tc netem`, Web Panel (`:8080`) |
| **Server1** | Ubuntu Server 24.04 LTS | Adaptör 1: `LAN1` (`192.168.101.5/24`, GW `.251`) | Birinci HTTP backend (`:8000`), `systemd` (`CPUQuota=100%`), yedekleme kaynağı |
| **Server2** | Ubuntu Server 24.04 LTS | Adaptör 1: `LAN1` (`192.168.101.6/24`, GW `.251`) | İkinci HTTP backend (`:8000`), `systemd` (`CPUQuota=30%`), yedekleme hedefi |
| **Client1** | Ubuntu Server 24.04 LTS | Adaptör 1: `LAN2` (`192.168.102.5/24`, GW `.251`) | `wrk` / `ab` / `curl` ile otomatik yük üretimi ve ölçüm |
| **Client2** | Windows 11 (UEFI + TPM 2.0 + Secure Boot) | Adaptör 1: `LAN2` (`192.168.102.6/24`, GW `.251`) | PowerShell HTTP erişim, `/info` dağılımı ve failover testleri |

## HTTP Endpoint'leri

- `GET /health` — HAProxy aktif sağlık kontrolü (`inter 1000ms fall 2 rise 2`)
- `GET /info` — Hostname, sunucu adı, toplam istek sayısı ve durum bilgisi
- `GET /api/test` — Hafif performans ölçüm endpoint'i
- `GET /api/work` — Kontrollü SHA-256 CPU yükü endpoint'i (yalnızca test ağından erişilebilir)
- `GET /api/metrics` — `/proc` tabanlı canlı CPU, bellek (RSS/MemInfo) ve load average verileri
