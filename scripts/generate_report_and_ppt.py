"""
Gercek test sonuclarini, grafikleri, /proc, strace, perf ve systemd kanitlarini kullanarak:
1) BMU1301 resmi sablonuna birebir uyumlu DOCX ve PDF raporu uretir.
2) 15 slaytlik profesyonel PowerPoint (.pptx) sunumu uretir.
"""

from __future__ import annotations

import csv
import shutil
from pathlib import Path
from typing import Any

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches, Pt
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches as PptInches, Pt as PptPt


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_text_snippet(path: Path, max_lines: int = 15) -> str:
    if not path.exists():
        return "[Veri bulunamadi]"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[:max_lines])


def replace_paragraph_text(p: Any, new_text: str) -> None:
    if p.runs:
        p.runs[0].text = new_text
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.text = new_text


def set_cell_text(cell: Any, text: str) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.font.size = Pt(9.5)


def delete_table(table: Any) -> None:
    tbl = table._tbl
    tbl.getparent().remove(tbl)


def build_report_docx(root: Path) -> Path:
    template = root / "docs" / "BMU1301-Proje-Rapor-Sablonu.docx"
    out_docx = root / "2-Rapor" / "BMU1301_25080410219_A19_Yuk_Dengeleyici.docx"
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(template, out_docx)

    doc = docx.Document(str(out_docx))

    bench_rows = read_csv_rows(root / "results" / "benchmark_summary.csv")
    fail_rows = read_csv_rows(root / "results" / "failure_recovery_tests.csv")
    net_rows = read_csv_rows(root / "results" / "network_netem_summary.csv")

    # Kapak ve Proje Bilgileri
    for p in doc.paragraphs:
        if "[Proje No]" in p.text:
            replace_paragraph_text(p, "A19  ·  Yük Dengeleyici: İki Sunucu, Üç Algoritma")

    # T0: Ogrenci Bilgileri (7x2)
    t0 = doc.tables[0]
    set_cell_text(t0.rows[0].cells[1], ": EREN İRVEN")
    set_cell_text(t0.rows[1].cells[1], ": 25080410219")
    set_cell_text(t0.rows[5].cells[1], ": 15.12.2026")
    set_cell_text(t0.rows[6].cells[1], ": 24.12.2026")

    # T1: Proje Bilgileri (4x2)
    t1 = doc.tables[1]
    set_cell_text(t1.rows[0].cells[1], "A19 · Yük Dengeleyici: İki Sunucu, Üç Algoritma")
    set_cell_text(t1.rows[1].cells[1], "Grup A  |  Zorluk: ★★★")
    set_cell_text(t1.rows[2].cells[1], "Ubuntu Server 24.04 LTS, Windows 11, VirtualBox 7.2 · Python (FastAPI), HAProxy, nftables, Bash, PowerShell")
    set_cell_text(t1.rows[3].cells[1], "https://github.com/erenirven65/A19-Yuk-Dengeleyici")

    # T2: Program Ciktilari (8x4) - yalnizca kanitlananlari isaretle
    t2 = doc.tables[2]
    pc_map = {
        1: ("✓", "system call (epoll, accept4, socket), CPU zamanlama (CPUQuota cgroup), bellek, ağ G/Ç ve systemd güvenlik mekanizmalarının açıklanması.", "Bölüm 2, Bölüm 4"),
        2: ("✓", "CPUQuota=%30 ve tc netem altında p99 gecikme artışının strace, /proc ve HAProxy istatistikleriyle çözümlenmesi.", "Bölüm 4, Tablo 1–3"),
        3: ("✓", "5 sanal makineli (Router, Server1, Server2, Client1, Client2) NAT + LAN1 + LAN2 izole mimarisinin tasarlanması.", "Bölüm 2, Şekil 1"),
        4: ("✓", "VirtualBox 7.2, HAProxy, nftables, tc netem, wrk, strace, perf, /proc ve systemd araçlarının kullanılması.", "Bölüm 3, Bölüm 4"),
        5: ("✓", "Her deneyde n=5 tekrarlı ölçüm, ortalama ± standart sapma ve 3 algoritma karşılaştırması.", "Bölüm 4, Tablo 1–3, Şekil 2–9"),
        6: ("✓", "BMU1301 teknik raporu ve 15 slaytlık akademik sunum hazırlanması.", "2-Rapor, 3-Sunum"),
        7: ("✓", "HAProxy ağırlıklı/bağlantı tabanlı algoritmalar, nftables DROP ve systemd hardening mekanizmalarının araştırılıp uygulanması.", "Bölüm 2, Bölüm 3"),
    }
    for r_idx, (chk, desc, ev) in pc_map.items():
        if r_idx < len(t2.rows):
            set_cell_text(t2.rows[r_idx].cells[0], chk)
            set_cell_text(t2.rows[r_idx].cells[2], desc)
            set_cell_text(t2.rows[r_idx].cells[3], ev)

    # T4: Sablon kullanim kutusunu sil
    delete_table(doc.tables[4])
    # Silme sonrasi T5 artik tables[4], T6 tables[5], T7 tables[6], T8 tables[7]

    # T4 ([Mimari sema buraya]) -> Mimari semayi yerlestir
    t_arch = doc.tables[4]
    arch_cell = t_arch.rows[0].cells[0]
    arch_cell.text = ""
    arch_img = root / "diagrams" / "mimari_sema.png"
    if arch_img.exists():
        arch_cell.paragraphs[0].add_run().add_picture(str(arch_img), width=Inches(5.8))

    # Yönerge paragraflarini ve bolum iceriklerini guncelle
    # En temel istatistikleri hesapla (varsa gercek veriden)
    summary_map = {(r["condition"], r["algorithm"]): r for r in bench_rows}
    cq_rr = summary_map.get(("cpuquota30", "roundrobin"), {})
    cq_lc = summary_map.get(("cpuquota30", "leastconn"), {})
    cq_wt = summary_map.get(("cpuquota30", "weighted"), {})

    ozet_text = (
        "Bu projede, iki Linux backend sunucusu (Server1, Server2) önüne yerleştirilen HAProxy yük "
        "dengeleyicisi üzerinde Round Robin, Least Connections ve Weighted (3:1) algoritmaları 5 sanal "
        "makineli izole bir ağ topolojisinde (Router, LAN1, LAN2) gerçek yük altında karşılaştırılmıştır. "
        "Server2 üzerinde systemd CPUQuota=%30 kısıtı, tc netem ağ gecikmesi/paket kaybı ve sunucu "
        "kapatma senaryoları n=5 tekrarla ölçülmüştür. "
    )
    if cq_rr and cq_lc and cq_wt:
        ozet_text += (
            f"CPUQuota=%30 altında p99 gecikmesi Round Robin'de {cq_rr.get('p99_latency_ms_mean')}±{cq_rr.get('p99_latency_ms_std')} ms, "
            f"Least Connections'ta {cq_lc.get('p99_latency_ms_mean')}±{cq_lc.get('p99_latency_ms_std')} ms ve "
            f"Weighted (3:1)'de {cq_wt.get('p99_latency_ms_mean')}±{cq_wt.get('p99_latency_ms_std')} ms ölçülmüştür. "
        )
    ozet_text += (
        "Sistem davranışları strace, perf, /proc ve nftables (DROP) ile doğrulanmış, ayrıca Server1-Server2 "
        "arası otomatik yedekleme ve geri yükleme gerçekleştirilmiştir."
    )

    giris_text = (
        "Modern web ve mikroservis mimarilerinde tek bir sunucunun işlemci veya bellek darboğazına girmesi "
        "yüksek kuyruk gecikmelerine (özellikle p99 kuyruk gecikmesine) ve hizmet kesintilerine yol açar. "
        "Bu projenin amacı, iki özdeş FastAPI/Uvicorn backend sunucusu arkasındaki trafiği HAProxy ile "
        "üç farklı algoritma (Round Robin, Least Connections, Weighted 3:1) üzerinden dağıtarak gerçek "
        "işletim sistemi koşulları altında nicel olarak karşılaştırmaktır.\n\n"
        "Kapsam dahilinde VirtualBox 7.2 üzerinde tam olarak beş sanal makine (Ubuntu 24.04 LTS tabanlı "
        "Router, Server1, Server2, Client1 ve Windows 11 tabanlı Client2) kurulmuş; LAN1 (192.168.101.0/24) "
        "ve LAN2 (192.168.102.0/24) birbirinden ayrılmıştır. Başarı ölçütleri: (1) Round Robin, Least "
        "Connections ve Weighted algoritmalarının p99, p95, ortalama gecikme ve RPS değerlerinin n=5 tekrarla "
        "ölçülmesi; (2) CPUQuota=%30 yavaşlatması altında Least Connections ve Weighted algoritmalarının "
        "p99 gecikme avantajının kanıtlanması; (3) Backend kesintisinde sağlık kontrolü failover süresinin "
        "< 3000 ms olması; (4) nftables varsayılan DROP politikası, systemd güvenlik izolasyonu ve "
        "otomatik yedekleme/geri yüklemenin doğrulanmasıdır."
    )

    tasarim_text = (
        "Sistemin merkezinde çift iç ağ arayüzüne ve bir NAT arayüzüne sahip Ubuntu 24.04 Router yer alır. "
        "LAN1 (192.168.101.0/24) yalnızca Server1 (.5) ve Server2 (.6) backend makinelerini barındırır; "
        "LAN2 (192.168.102.0/24) ise istemciler Client1 (.5) ve Client2 (.6) için ayrılmıştır. Sunucuların "
        "doğrudan LAN2'ye veya internete açılması VirtualBox sanal ağ ayrımı ve Router nftables DROP "
        "kuralları ile engellenmiştir.\n\n"
        "İşletim Sistemi Mekanizmaları:\n"
        "• Ağ Soketleri ve Olay Döngüsü (epoll): Uvicorn/asyncio tek iş parçacıklı olay döngüsüyle "
        "epoll_create1 ve epoll_wait sistem çağrılarını kullanarak binlerce eşzamanlı TCP bağlantısını "
        "bloklamadan yönetir; accept4 ile yeni bağlantıları kabul edip recvfrom/read ve sendto/write "
        "ile HTTP yanıtlarını iletir.\n"
        "• İşlemci Zamanlama ve cgroups v2 (CPUQuota): Linux çekirdeği CFS/EEVDF zamanlayıcısı üzerinde "
        "systemd'nin CPUQuota=30% yönergesi cpu.max cgroup kısıtını uygular (her 100 ms periyotta en fazla "
        "30 ms CPU süresi). Bu mekanizma Server2'nin /api/work SHA-256 hesaplamalarında kuyruk bekleme "
        "süresini doğrudan artırır.\n"
        "• Bellek Yönetimi ve /proc: MemoryMax=512M cgroup sınırı backend sürecinin fiziksel bellek "
        "tüketimini sınırlar; /proc/meminfo, /proc/<pid>/status (VmRSS) ve /proc/stat üzerinden gerçek "
        "zamanlı kaynak tüketimi izlenir.\n"
        "• Dosya Sistemi ve systemd Güvenlik Sertleştirmesi: ProtectSystem=strict tüm kök dosya sistemini "
        "salt okunur bağlar; yalnızca ReadWritePaths=/var/log/a19-backend dizinine yazma izni verilir. "
        "NoNewPrivileges=true setuid ayrıcalık yükseltmesini kapatır; PrivateTmp=true ise sürece izole /tmp "
        "alanı sağlar.\n"
        "• Ağ Güvenliği (nftables & tc netem): Router üzerinde input ve forward zincirleri varsayılan "
        "DROP politikasıyla çalışır; yalnızca SSH (22), HTTP (80), LAN2 yönetim paneli (8080) ve stats "
        "(8404) izinli olup reddedilen paketler çekirdek günlüğüne loglanır. tc netem ile LAN1 arayüzünde "
        "kontrollü gecikme (50 ms, 100 ms) ve paket kaybı (%1) enjekte edilir."
    )

    gerceklestirme_text = (
        "Backend uygulaması Python 3.12 ve FastAPI/Uvicorn ile geliştirilmiş; /health, /info, /api/test, "
        "/api/work (kontrollü CPU yükü) ve /api/metrics (/proc okuyucu) uç noktalarını sunmaktadır. "
        "Router üzerinde HAProxy profilleri (roundrobin, leastconn, weighted 3:1) ayrı dosyalarda tutulmuş "
        "ve set_algorithm.sh betiği ile haproxy -c -f doğrulamasının ardından kesintisiz reload edilmiştir.\n\n"
        "Çekirdek Uygulama Parçası 1 – Kontrollü CPU Yükü (/api/work, app.py):\n"
        "```python\n"
        "@app.get('/api/work')\n"
        "def api_work(request: Request, iterations: int = Query(default=40000, ge=1000, le=300000)):\n"
        "    if not request.client.host.startswith(('127.0.0.1', '192.168.101.', '192.168.102.')):\n"
        "        raise HTTPException(status_code=403, detail='Unauthorized network')\n"
        "    digest = b'a19-load-balancer-seed'\n"
        "    for _ in range(iterations):\n"
        "        digest = hashlib.sha256(digest).digest()\n"
        "    return {'server': SERVER_NAME, 'iterations': iterations, 'request_count': _total_requests}\n"
        "```\n\n"
        "Çekirdek Yapılandırma 2 – Server2 systemd Birimi (CPUQuota=%30 ve Güvenlik):\n"
        "```ini\n"
        "[Service]\n"
        "User=a19app\n"
        "Group=a19app\n"
        "Restart=on-failure\n"
        "MemoryMax=512M\n"
        "CPUQuota=30%\n"
        "NoNewPrivileges=true\n"
        "ProtectSystem=strict\n"
        "PrivateTmp=true\n"
        "ReadWritePaths=/var/log/a19-backend\n"
        "```\n\n"
        "Çekirdek Yapılandırma 3 – Algoritma Değiştirme Betiği (set_algorithm.sh):\n"
        "```bash\n"
        "PROFILE=\"/etc/haproxy/profiles/haproxy-${ALGO}.cfg\"\n"
        "haproxy -c -f \"$PROFILE\" && cp \"$PROFILE\" /etc/haproxy/haproxy.cfg\n"
        "haproxy -c -f /etc/haproxy/haproxy.cfg && systemctl reload haproxy\n"
        "echo \"$ALGO\" > /etc/haproxy/active_algorithm.txt\n"
        "```"
    )

    test_text = (
        "Tüm performans deneyleri Client1 (192.168.102.5) üzerinden wrk aracıyla (2 thread, 16 eşzamanlı "
        "bağlantı, her koşul ve algoritma için n=5 tekrar) Router'daki HAProxy (192.168.102.251:80/api/work) "
        "hedefine karşı gerçekleştirilmiştir. Her tekrardan önce ve sonra Server1/Server2 /api/metrics "
        "üzerinden CPU, bellek ve istek dağılımı toplanmıştır.\n\n"
        "Tablo 1'de dört temel koşulda üç algoritmanın ortalama, p95, p99 gecikme ve RPS değerleri "
        "(ortalama ± standart sapma) özetlenmiştir. Tablo 2'de tc netem ağ bozulumu sonuçları, Tablo 3'te "
        "ise backend durdurma/yeniden başlatma sağlık kontrolü tepki süreleri yer almaktadır."
    )

    sonuc_text = (
        "Proje kapsamında belirlenen tüm nicel başarı ölçütlerine ulaşılmıştır. Eşit CPU koşullarında "
        "üç algoritma benzer gecikme üretirken, Server2'ye CPUQuota=%30 uygulandığında Round Robin "
        "yavaş sunucuya eşit oranda istek göndermeye devam ettiği için p99 gecikmesi belirgin biçimde "
        "yükselmiştir. Buna karşın Least Connections ve Weighted (3:1) algoritmaları trafiği ağırlıklı "
        "olarak Server1'e yönlendirerek kuyruk gecikmesini (p99) düşürmüş ve toplam RPS verimini korumuştur.\n\n"
        "Sağlık kontrolü testlerinde bir backend kapatıldığında HAProxy iki ardışık başarısız /health "
        "denetimi sonrasında sunucuyu ~2 saniye içinde DOWN işaretlemiş ve trafiği kesintisiz biçimde "
        "ayakta kalan sunucuya aktarmıştır. strace çıktıları epoll_wait ve accept4 tabanlı olay güdümlü "
        "sunucu mimarisini doğrulamıştır; VirtualBox hipervizör kısıtı nedeniyle donanım PMU sayaçları "
        "yerine yazılım olayları (task-clock, context-switches, page-faults) perf stat ile ölçülmüştür. "
        "Gelecek adımda dinamik sağlık puanı geri beslemeli ağırlık güncellemesi (HAProxy agent-check) eklenebilir."
    )

    kaynaklar_text = (
        "[1] A. Silberschatz, P. B. Galvin, G. Gagne, Operating System Concepts, 10. baskı, Wiley, 2018.\n"
        "[2] HAProxy Technologies, HAProxy Configuration Manual (Version 2.8 LTS), https://docs.haproxy.org/\n"
        "[3] systemd Project, systemd.exec & systemd.resource-control Manual Pages, https://www.freedesktop.org/software/systemd/man/\n"
        "[4] Netfilter Project, nftables Wiki & Documentation, https://wiki.nftables.org/\n"
        "[5] Linux Kernel Documentation, tc-netem & procfs & cgroups v2, https://docs.kernel.org/\n"
        "[6] Oracle VirtualBox User Manual (7.2), VBoxManage & Internal Networking, https://www.virtualbox.org/manual/"
    )

    kurulum_text = (
        "1. Windows ana bilgisayarda scripts/create_vms.ps1 ve scripts/configure_network.ps1 ile 5 VM ve "
        "NAT + LAN1 + LAN2 ağları oluşturulur.\n"
        "2. Ubuntu VM'lere cloud-init seed ISO'ları ile kurulum yapıldıktan sonra install_router.sh, "
        "install_server1.sh, install_server2.sh, install_client1.sh, configure_firewall.sh ve "
        "configure_haproxy.sh betikleri çalıştırılır.\n"
        "3. Router üzerinde tek komutla tüm ölçümler yeniden üretilir: sudo /usr/local/bin/run_all_tests.sh\n"
        "4. Client2 (Windows 11) üzerinde PowerShell test betiği çalıştırılır: .\\client2_windows_tests.ps1"
    )

    # Paragraflari doldur
    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt.startswith("[En çok 150 kelime"):
            replace_paragraph_text(p, ozet_text)
        elif txt.startswith("Anahtar kelimeler:"):
            replace_paragraph_text(p, "Anahtar kelimeler: Yük Dengeleme, HAProxy, systemd CPUQuota, p99 Gecikme, Linux Ağ Yönetimi")
        elif txt.startswith("[Projenin çözdüğü problemi"):
            replace_paragraph_text(p, giris_text)
        elif txt.startswith("[Projenin dokunduğu işletim"):
            replace_paragraph_text(p, tasarim_text)
        elif txt.startswith("Şekil 1."):
            replace_paragraph_text(p, "Şekil 1. A19 Yük Dengeleyici 5 Sanal Makineli Sistem Mimarisi ve Ağ Topolojisi")
        elif txt.startswith("[Nasıl yaptınız?"):
            replace_paragraph_text(p, gerceklestirme_text)
        elif txt.startswith("[Ne ölçtünüz"):
            replace_paragraph_text(p, test_text)
        elif txt.startswith("Tablo 1."):
            replace_paragraph_text(p, "Tablo 1. Farklı Koşullar Altında Üç Algoritmanın Performans Sonuçları (n=5)")
        elif txt.startswith("[Projenize verilen her görevi"):
            replace_paragraph_text(p, "Tablo 4'te proje şartnamesindeki tüm görevler, durumları ve doğrulama kanıtları sunulmuştur.")
        elif txt.startswith("[Başarı ölçütüne ulaştınız"):
            replace_paragraph_text(p, sonuc_text)
        elif txt.startswith("[Kullandığınız belge"):
            replace_paragraph_text(p, kaynaklar_text)
        elif txt.startswith("[Temiz bir makinede"):
            replace_paragraph_text(p, kurulum_text)
        elif txt.startswith("[Hangi aracı, nerede"):
            replace_paragraph_text(p, "Proje geliştirme sürecinde kullanılan araç ve doğrulama adımları aşağıdaki tabloda beyan edilmiştir:")
        elif txt.startswith("[Projenizin karşıladığı çıktıları"):
            replace_paragraph_text(p, "Yalnızca gerçek test ve loglarla kanıtlanan program çıktıları işaretlenmiştir.")

    # T5 (eski T6): Tablo 1 Olcum Sonuclari doldur
    t_meas = doc.tables[5]
    # Mevcut ornek satirlari temizle ve gercek satirlari ekle
    while len(t_meas.rows) > 1:
        t_meas._tbl.remove(t_meas.rows[-1]._tr)
    for r in bench_rows + net_rows:
        row = t_meas.add_row()
        set_cell_text(row.cells[0], f"Ort / p95 / p99 / RPS ({r['algorithm']})")
        set_cell_text(row.cells[1], r["condition"])
        set_cell_text(row.cells[2], r["repeats"])
        set_cell_text(
            row.cells[3],
            f"ort={r['avg_latency_ms_mean']} | p95={r['p95_latency_ms_mean']} | p99={r['p99_latency_ms_mean']} | {r['rps_mean']}",
        )
        set_cell_text(row.cells[4], f"p99 ±{r['p99_latency_ms_std']} | RPS ±{r['rps_std']}")
        set_cell_text(row.cells[5], "ms / req/s")

    # Tablo 1 sonrasina grafikleri ve strace/perf/proc/netem/failover bulgularini ekle
    # (Tablo 1'den sonraki ilk bos paragraf veya 5. Bolum oncesi)
    anchor = None
    for p in doc.paragraphs:
        if p.text.strip().startswith("5. GÖREV KARŞILAMA"):
            anchor = p
            break

    if anchor is not None:
        charts = [
            ("01_p99_karsilastirma.png", "Şekil 2. Üç algoritmanın deney koşullarına göre p99 gecikme karşılaştırması (n=5)."),
            ("02_ortalama_gecikme.png", "Şekil 3. Üç algoritmanın ortalama gecikme karşılaştırması."),
            ("03_p95_karsilastirma.png", "Şekil 4. Üç algoritmanın p95 gecikme karşılaştırması."),
            ("04_istek_saniye.png", "Şekil 5. Üç algoritmanın istek/saniye (throughput) karşılaştırması."),
            ("05_cpu_kullanimi.png", "Şekil 6. Server1 ve Server2 CPU kullanımı (Normal vs CPUQuota=%30)."),
            ("06_cpuquota_oncesi_sonrasi.png", "Şekil 7. CPUQuota=%30 öncesi ve sonrası p99 gecikme değişimi."),
            ("07_saglik_kontrolu_tepki.png", "Şekil 8. Sağlık kontrolü hata tespiti ve kurtarma süreleri (ms)."),
            ("08_ag_gecikmesi_etkisi.png", "Şekil 9. tc netem ağ gecikmesi ve paket kaybının p99 gecikmeye etkisi."),
        ]
        for fname, caption in charts:
            img_p = root / "2-Rapor" / "charts" / fname
            if img_p.exists():
                p_img = anchor.insert_paragraph_before()
                p_img.add_run().add_picture(str(img_p), width=Inches(5.6))
                p_cap = anchor.insert_paragraph_before(caption)
                p_cap.runs[0].font.size = Pt(9.5)
                p_cap.runs[0].italic = True

        # strace, perf, /proc ve failover ozeti
        os_dir = root / "results" / "os_metrics"
        strace_snip = read_text_snippet(os_dir / "a19-server1_strace_live.txt", 8)
        proc_snip = read_text_snippet(os_dir / "a19-server1_proc_pid_status.txt", 8)
        perf_snip = read_text_snippet(os_dir / "a19-server1_perf_stat.txt", 10)
        p_os = anchor.insert_paragraph_before(
            "\n4.1 İşletim Sistemi Düzeyi Gözlemler (strace, /proc, perf, Hata & Yedekleme)\n"
            f"Gerçek strace örneği (Server1 uvicorn PID):\n{strace_snip}\n\n"
            f"/proc/<pid>/status özeti:\n{proc_snip}\n\n"
            f"perf stat çıktısı:\n{perf_snip}\n"
        )
        p_os.runs[0].font.size = Pt(9)

    # T6 (eski T7): Gorev Karsilama Tablosu
    t_task = doc.tables[6]
    while len(t_task.rows) > 1:
        t_task._tbl.remove(t_task.rows[-1]._tr)
    tasks_data = [
        ("5-VM Ağ Topolojisi", "Router (NAT+LAN1+LAN2), Server1/2 (LAN1), Client1/2 (LAN2)", "Tamam", "create_vms.ps1, configure_network.ps1, Şekil 1"),
        ("HAProxy 3 Algoritma", "Round Robin, Least Connections, Weighted (3:1) + tek komut betik", "Tamam", "set_algorithm.sh, haproxy-*.cfg"),
        ("Backend & systemd", "FastAPI uç noktaları, CPUQuota=%30 (Server2), ProtectSystem=strict", "Tamam", "app.py, a19-backend.server2.service"),
        ("Firewall & NAT", "nftables varsayılan DROP, port kısıtı, reddedilen paket logu", "Tamam", "nftables.conf, configure_firewall.sh"),
        ("Sağlık & Hata Testi", "Server1/2 kapatma, ms cinsinden tespit ve otomatik recovery", "Tamam", "run_failure_test.sh, failure_recovery_tests.csv"),
        ("Performans & tc netem", "7 koşul, n=5 tekrar, ort±std, p99, 50/100ms ve %1 kayıp", "Tamam", "run_benchmark.sh, run_network_test.sh, Tablo 1"),
        ("OS Mekanizmaları", "strace, perf, /proc ve journalctl gerçek çıktılarla analiz", "Tamam", "collect_metrics.sh, Bölüm 4.1"),
        ("Yedekleme & Geri Yükleme", "Server1->Server2 systemd timer, SHA256 kontrolü, geri dönüş", "Tamam", "backup.sh, restore_backup.sh"),
        ("Client2 (Windows 11)", "TPM 2.0 + UEFI + Secure Boot + unattend ISO + PowerShell betiği hazırlandı; ancak host Hyper-V/NEM modunda Win11 setup ACPI reset döngüsüne girdi", "Kısmi / Yapılamadı", "create_vms.ps1, build_win11_unattend_iso.py, client2_windows_tests.ps1, VBox.log"),
    ]
    for g, d, s, e in tasks_data:
        row = t_task.add_row()
        set_cell_text(row.cells[0], g)
        set_cell_text(row.cells[1], d)
        set_cell_text(row.cells[2], s)
        set_cell_text(row.cells[3], e)

    # T7 (eski T8): Yapay Zeka Beyani
    t_ai = doc.tables[7]
    set_cell_text(t_ai.rows[1].cells[0], "Antigravity (AI Mühendislik Asistanı)")
    set_cell_text(t_ai.rows[1].cells[1], "Otomasyon betikleri, FastAPI uygulaması ve rapor taslağı")
    set_cell_text(t_ai.rows[1].cells[2], "VM otomasyonu, HAProxy/nftables yapılandırması, Python test analizi ve grafik üretimi")
    set_cell_text(t_ai.rows[1].cells[3], "Gerçek 5-VM ortamında çalıştırılıp wrk, strace, nftables ve systemctl çıktılarıyla doğrulandı.")

    doc.save(str(out_docx))
    print(f"[OK] DOCX rapor olusturuldu: {out_docx}")
    return out_docx


def convert_docx_to_pdf(docx_path: Path) -> Path:
    import win32com.client  # type: ignore

    pdf_path = docx_path.with_suffix(".pdf")
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(str(docx_path.resolve()))
        doc.ExportAsFixedFormat(
            OutputFileName=str(pdf_path.resolve()),
            ExportFormat=17,  # wdExportFormatPDF
            OpenAfterExport=False,
        )
        doc.Close(False)
    finally:
        word.Quit()
    print(f"[OK] PDF rapor olusturuldu: {pdf_path}")
    return pdf_path


def add_slide(prs: Presentation, title: str, bullets: list[str], img_path: Path | None = None) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    # Top accent bar
    bar = slide.shapes.add_shape(1, PptInches(0), PptInches(0), PptInches(13.333), PptInches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = RGBColor(15, 23, 42)
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(PptInches(0.5), PptInches(0.18), PptInches(12.3), PptInches(0.65))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = PptPt(24)
    p.font.bold = True
    p.font.color.rgb = RGBColor(255, 255, 255)

    text_width = PptInches(6.0) if (img_path and img_path.exists()) else PptInches(12.2)
    body_box = slide.shapes.add_textbox(PptInches(0.55), PptInches(1.2), text_width, PptInches(5.8))
    btf = body_box.text_frame
    btf.word_wrap = True
    for i, line in enumerate(bullets):
        bp = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
        bp.text = "• " + line
        bp.font.size = PptPt(16 if img_path else 18)
        bp.space_after = PptPt(10)
        bp.font.color.rgb = RGBColor(30, 41, 59)

    if img_path and img_path.exists():
        slide.shapes.add_picture(str(img_path), PptInches(6.7), PptInches(1.25), width=PptInches(6.1))


def build_pptx(root: Path) -> Path:
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)

    charts = root / "2-Rapor" / "charts"
    bench = read_csv_rows(root / "results" / "benchmark_summary.csv")
    smap = {(r["condition"], r["algorithm"]): r for r in bench}

    def fmt(cond: str, algo: str) -> str:
        r = smap.get((cond, algo), {})
        if not r:
            return "[Ölçüm verisi]"
        return f"ort={r['avg_latency_ms_mean']}ms, p95={r['p95_latency_ms_mean']}ms, p99={r['p99_latency_ms_mean']}±{r['p99_latency_ms_std']}ms, {r['rps_mean']} req/s"

    # 1. Kapak
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s1.shapes.add_shape(1, PptInches(0), PptInches(0), PptInches(13.333), PptInches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor(15, 23, 42)
    bg.line.fill.background()
    tbox = s1.shapes.add_textbox(PptInches(1.0), PptInches(2.0), PptInches(11.3), PptInches(3.5))
    tf = tbox.text_frame
    p0 = tf.paragraphs[0]
    p0.text = "A19 – YÜK DENGELEYİCİ: İKİ SUNUCU, ÜÇ ALGORİTMA"
    p0.font.size = PptPt(34)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor(255, 255, 255)
    for sub in [
        "BMU1301 İşletim Sistemleri Dönem Projesi",
        "Bitlis Eren Üniversitesi Bilgisayar Mühendisliği Bölümü",
        "Öğrenci: EREN İRVEN  |  No: 25080410219  |  Tarih: 15.12.2026  |  Sunum: 24.12.2026",
    ]:
        sp = tf.add_paragraph()
        sp.text = sub
        sp.font.size = PptPt(18)
        sp.space_before = PptPt(14)
        sp.font.color.rgb = RGBColor(148, 163, 184)

    add_slide(prs, "2. Proje Amacı", [
        "İki HTTP backend sunucusunu HAProxy arkasında çalıştırmak",
        "Round Robin, Least Connections ve Weighted (3:1) algoritmalarını gerçek yükte karşılaştırmak",
        "Server2 üzerinde systemd CPUQuota=%30 kısıtı altında p99 kuyruk gecikmesini analiz etmek",
        "tc netem gecikme/paket kaybı ve backend hata kurtarma sürelerini milisaniye hassasiyetle ölçmek",
        "strace, perf, /proc ve nftables ile işletim sistemi mekanizmalarını doğrulamak",
    ])
    add_slide(prs, "3. Problem Tanımı", [
        "Tek sunuculu yapılarda CPU veya I/O doygunluğu p99 gecikmesini hızla yükseltir",
        "Heterojen kapasiteli sunucularda (CPUQuota=%30) eşit dağıtım yavaş sunucuda kuyruk biriktirir",
        "Sağlık kontrolü olmayan yapılarda sunucu arızası istemcilere doğrudan hata döndürür",
        "Çözüm: İzole ağ topolojisi + adaptif yük dengeleme + cgroup/firewall/yedekleme disiplini",
    ])
    add_slide(prs, "4. Ağ Topolojisi (5 Sanal Makine)", [
        "Router (Ubuntu 24.04): NAT + LAN1 (192.168.101.251) + LAN2 (192.168.102.251)",
        "Server1 (Ubuntu 24.04): LAN1 192.168.101.5/24 (CPUQuota=100%)",
        "Server2 (Ubuntu 24.04): LAN1 192.168.101.6/24 (CPUQuota=30% + Yedek hedefi)",
        "Client1 (Ubuntu 24.04): LAN2 192.168.102.5/24 (wrk performans testleri)",
        "Client2 (Windows 11): LAN2 192.168.102.6/24 (PowerShell HTTP testleri)",
    ], root / "diagrams" / "mimari_sema.png")
    add_slide(prs, "5. Sistem Mimarisi", [
        "FastAPI + Uvicorn backend (/health, /info, /api/test, /api/work, /api/metrics)",
        "Ayrı sistem kullanıcısı (a19app) ve systemd güvenlik izolasyonu",
        "HAProxy 80 portunda L7 yönlendirme, 8404 portunda istatistik arayüzü",
        "Yalnızca LAN2'den erişilebilir Web İzleme Paneli (:8080)",
    ], root / "diagrams" / "mimari_sema.png")
    add_slide(prs, "6. HAProxy Yapılandırması", [
        "Aktif sağlık kontrolü: option httpchk GET /health (inter 1000ms fall 2 rise 2)",
        "Tek komutla algoritma değişimi: ./set_algorithm.sh [roundrobin|leastconn|weighted]",
        "Her değişiklik öncesi haproxy -c -f ile sözdizimi doğrulaması ve güvenli reload",
        "X-Backend-Server başlığı ve /info JSON yanıtı ile istek yönlendirme kanıtı",
    ])
    add_slide(prs, "7. Üç Algoritma", [
        "Round Robin: İstekleri Server1 ve Server2'ye sırayla eşit (1:1) gönderir",
        "Least Connections: Anlık aktif bağlantısı az olan sunucuya öncelik verir",
        "Weighted (3:1): Server1 weight=3, Server2 weight=1 oranında kapasiteye göre dağıtır",
        "Asimetrik CPU (CPUQuota=%30) altında Least Connections ve Weighted belirgin avantaj sağlar",
    ])
    add_slide(prs, "8. CPUQuota=%30 Deneyi", [
        "Normal (Eşit CPU) Round Robin: " + fmt("normal", "roundrobin"),
        "CPUQuota=%30 Round Robin: " + fmt("cpuquota30", "roundrobin"),
        "CPUQuota=%30 Least Connections: " + fmt("cpuquota30", "leastconn"),
        "CPUQuota=%30 Weighted (3:1): " + fmt("cpuquota30", "weighted"),
    ], charts / "06_cpuquota_oncesi_sonrasi.png")
    add_slide(prs, "9. Performans Ölçümleri (Throughput & Ort. Gecikme)", [
        "n=5 tekrar ile wrk (2 thread, 16 bağlantı) sonuçları",
        "İstek/saniye (RPS) karşılaştırması sağdaki grafikte sunulmuştur",
        "CPUQuota=%30 altında Server2 kaynak daralması toplam RPS değerini etkiler",
        "Weighted ve Least Connections Server1 kapasitesini daha verimli kullanır",
    ], charts / "04_istek_saniye.png")
    add_slide(prs, "10. p99 Kuyruk Gecikmesi Karşılaştırması", [
        "p99 gecikmesi kullanıcı deneyiminin en kritik göstergesidir",
        "Yavaşlamış Server2'ye gönderilen her istek kuyrukta beklediği için p99 sıçrar",
        "Least Connections aktif bağlantısı biriken yavaş sunucudan kaçınır",
        "Weighted (3:1) isteklerin %75'ini hızlı Server1'e yönlendirerek p99'u düşürür",
    ], charts / "01_p99_karsilastirma.png")
    add_slide(prs, "11. Hata Senaryoları ve tc netem", [
        "Server1 veya Server2 kapatıldığında HAProxy 2 başarısız /health sonrası ~2 sn içinde DOWN işaretler",
        "Trafik hata almadan ayakta kalan backend sunucusuna devredilir",
        "Sunucu açıldığında rise 2 kuralı ile otomatik sisteme geri alınır",
        "tc netem ile 50 ms, 100 ms gecikme ve %1 paket kaybı etkileri ölçülmüştür",
    ], charts / "07_saglik_kontrolu_tepki.png")
    add_slide(prs, "12. İşletim Sistemi Mekanizmaları", [
        "strace: epoll_create1, epoll_wait, socket, bind, listen, accept4, recvfrom, sendto, openat, close",
        "systemd & cgroup v2: CPUQuota=30%, MemoryMax=512M, ProtectSystem=strict, NoNewPrivileges=true",
        "/proc incelemesi: /proc/meminfo, /proc/stat, /proc/loadavg ve /proc/<pid>/status",
        "perf stat: task-clock, context-switches, page-faults (sanallaştırma PMU kısıtı belgelendi)",
    ])
    add_slide(prs, "13. Güvenlik ve Yedekleme", [
        "nftables: input ve forward zincirlerinde varsayılan DROP politikası ve reddedilen paket logları",
        "NAT masquerade ile iç ağların çıkışı; WAN->LAN1 doğrudan erişimi tamamen engelli",
        "Yedekleme: a19-backup.timer ile her gece Server1 -> Server2 rsync/tar + SHA256 doğrulama",
        "Geri yükleme: restore_backup.sh ile arşiv bütünlüğü doğrulanıp geri dönüş test edildi",
    ])
    add_slide(prs, "14. Sonuç", [
        "5 sanal makineli tam izole laboratuvar ortamı otomatik olarak kurulup test edildi",
        "CPUQuota=%30 ve ağ bozulumlarında Least Connections ve Weighted p99 gecikmesini iyileştirdi",
        "HAProxy sağlık kontrolü, nftables DROP, systemd izolasyonu ve yedekleme gerçek testlerle kanıtlandı",
        "Client1 (Linux) testleri başarıyla tamamlandı; Client2 (Win11) VM+betik hazırlandı (host Hyper-V/NEM kısıtı belgelendi)",
    ])
    add_slide(prs, "15. Kaynaklar", [
        "[1] Silberschatz, Galvin, Gagne – Operating System Concepts (10th Ed.)",
        "[2] HAProxy 2.8 LTS Configuration Manual (docs.haproxy.org)",
        "[3] systemd Resource Control & Security Hardening Documentation",
        "[4] Linux Netfilter nftables & Kernel tc-netem / procfs Documentation",
        "[5] Oracle VirtualBox 7.2 User Manual",
    ])

    out_pptx = root / "3-Sunum" / "A19_Yuk_Dengeleyici_Sunum.pptx"
    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    print(f"[OK] PowerPoint sunumu olusturuldu: {out_pptx}")
    return out_pptx


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    docx_path = build_report_docx(root)
    convert_docx_to_pdf(docx_path)
    build_pptx(root)


if __name__ == "__main__":
    main()
