"""
Gercek olcum CSV verilerinden teknik rapor ve sunum icin tum grafikleri uretir.
En az 5 tekrarli olcumlerden ortalama +/- standart sapma degerlerini gorsellestirir.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cbd5e1"
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3

ALGO_LABELS = {
    "roundrobin": "Round Robin",
    "leastconn": "Least Connections",
    "weighted": "Weighted (3:1)",
}
COLORS = {
    "roundrobin": "#2563eb",
    "leastconn": "#16a34a",
    "weighted": "#ea580c",
}


def save_fig(out_dir: Path, filename: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_dir / filename, dpi=200)
    plt.close()


def plot_grouped_metric(
    df: pd.DataFrame,
    conditions: list[str],
    cond_names: list[str],
    val_col: str,
    err_col: str,
    title: str,
    ylabel: str,
    out_dir: Path,
    filename: str,
) -> None:
    algos = ["roundrobin", "leastconn", "weighted"]
    x = np.arange(len(conditions))
    width = 0.25

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    for idx, algo in enumerate(algos):
        means, errs = [], []
        for cond in conditions:
            sub = df[(df["condition"] == cond) & (df["algorithm"] == algo)]
            means.append(float(sub[val_col].iloc[0]) if not sub.empty else 0.0)
            errs.append(float(sub[err_col].iloc[0]) if not sub.empty and err_col in sub else 0.0)
        bars = ax.bar(
            x + (idx - 1) * width,
            means,
            width,
            yerr=errs,
            capsize=4,
            label=ALGO_LABELS[algo],
            color=COLORS[algo],
            alpha=0.9,
        )
        for b in bars:
            h = b.get_height()
            ax.annotate(
                f"{h:.1f}",
                xy=(b.get_x() + b.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax.set_title(title, fontsize=12, fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(cond_names, fontsize=9)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.set_xlabel("Deney Kosulu (n=5 tekrar, hata cubuklari ±1 std. sapma)", fontsize=9)
    ax.legend(title="Algoritma")
    save_fig(out_dir, filename)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    results_dir = root / "results"
    charts_dir = root / "2-Rapor" / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    bench_sum = pd.read_csv(results_dir / "benchmark_summary.csv")
    conds = ["normal", "cpuquota30", "server1_down", "server2_down"]
    cnames = ["Normal\n(Eşit CPU)", "Server2\nCPUQuota=%30", "Server1\nKapalı", "Server2\nKapalı"]

    # 1. p99 gecikme karsilastirmasi
    plot_grouped_metric(
        bench_sum, conds, cnames, "p99_latency_ms_mean", "p99_latency_ms_std",
        "Üç Algoritmanın p99 Gecikme Karşılaştırması", "p99 Gecikme (ms)",
        charts_dir, "01_p99_karsilastirma.png",
    )
    # 2. Ortalama gecikme karsilastirmasi
    plot_grouped_metric(
        bench_sum, conds, cnames, "avg_latency_ms_mean", "avg_latency_ms_std",
        "Üç Algoritmanın Ortalama Gecikme Karşılaştırması", "Ortalama Gecikme (ms)",
        charts_dir, "02_ortalama_gecikme.png",
    )
    # 3. p95 gecikme karsilastirmasi
    plot_grouped_metric(
        bench_sum, conds, cnames, "p95_latency_ms_mean", "p95_latency_ms_std",
        "Üç Algoritmanın p95 Gecikme Karşılaştırması", "p95 Gecikme (ms)",
        charts_dir, "03_p95_karsilastirma.png",
    )
    # 4. Istek/saniye karsilastirmasi
    plot_grouped_metric(
        bench_sum, conds, cnames, "rps_mean", "rps_std",
        "Üç Algoritmanın İstek/Saniye (Throughput) Karşılaştırması", "İstek / Saniye (req/s)",
        charts_dir, "04_istek_saniye.png",
    )

    # 5. CPU kullanimi (Server1 vs Server2)
    sub_cpu = bench_sum[bench_sum["condition"].isin(["normal", "cpuquota30"])].copy()
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    cond_tr = {"normal": "Normal (%100)", "cpuquota30": "CPUQuota=%30"}
    labels = [f"{cond_tr.get(r['condition'], r['condition'])}\n({ALGO_LABELS.get(r['algorithm'], r['algorithm'])})" for _, r in sub_cpu.iterrows()]
    x = np.arange(len(labels))
    w = 0.35
    ax.bar(x - w / 2, pd.to_numeric(sub_cpu["s1_cpu_pct_mean"], errors="coerce").fillna(0), w, label="Server1 CPU (%)", color="#0284c7")
    ax.bar(x + w / 2, pd.to_numeric(sub_cpu["s2_cpu_pct_mean"], errors="coerce").fillna(0), w, label="Server2 CPU (%)", color="#dc2626")
    ax.set_title("Backend CPU Kullanımı Karşılaştırması (Normal vs Server2 CPUQuota=%30)", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("CPU Kullanımı (%)")
    ax.set_xlabel("Deney Koşulu ve Algoritma (n=5 tekrar ortalaması)")
    ax.legend()
    save_fig(charts_dir, "05_cpu_kullanimi.png")

    # 6. CPUQuota oncesi ve sonrasi p99 etkisi
    plot_grouped_metric(
        bench_sum, ["normal", "cpuquota30"],
        ["CPUQuota Öncesi\n(Server2=%100)", "CPUQuota Sonrası\n(Server2=%30)"],
        "p99_latency_ms_mean", "p99_latency_ms_std",
        "Server2 CPUQuota=%30 Öncesi ve Sonrası p99 Gecikme Etkisi",
        "p99 Gecikme (ms)",
        charts_dir, "06_cpuquota_oncesi_sonrasi.png",
    )

    # 7. Saglik kontrolu tepki suresi (n tekrar ort ± std)
    fail_df = pd.read_csv(results_dir / "failure_recovery_tests.csv")
    for col in ["first_fail_check_ms", "haproxy_down_ms", "haproxy_up_ms"]:
        fail_df[col] = pd.to_numeric(fail_df[col], errors="coerce")
    grp = fail_df.groupby("target", as_index=False).agg(
        first_mean=("first_fail_check_ms", "mean"),
        first_std=("first_fail_check_ms", "std"),
        down_mean=("haproxy_down_ms", "mean"),
        down_std=("haproxy_down_ms", "std"),
        up_mean=("haproxy_up_ms", "mean"),
        up_std=("haproxy_up_ms", "std"),
    ).fillna(0.0)
    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    x = np.arange(len(grp))
    w = 0.25
    b1 = ax.bar(x - w, grp["first_mean"], w, yerr=grp["first_std"], capsize=4, label="İlk Başarısız Kontrol", color="#f59e0b")
    b2 = ax.bar(x, grp["down_mean"], w, yerr=grp["down_std"], capsize=4, label="HAProxy DOWN Tespiti", color="#ef4444")
    b3 = ax.bar(x + w, grp["up_mean"], w, yerr=grp["up_std"], capsize=4, label="Kurtarma (UP) Süresi", color="#10b981")
    for bars in (b1, b2, b3):
        for b in bars:
            h = b.get_height()
            ax.annotate(f"{h:.0f}", xy=(b.get_x() + b.get_width() / 2, h), xytext=(0, 3),
                        textcoords="offset points", ha="center", va="bottom", fontsize=8)
    ax.set_title("Sağlık Kontrolü Hata Tespiti ve Kurtarma Tepki Süreleri", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(grp["target"])
    ax.set_ylabel("Süre (ms)")
    ax.set_xlabel("Kapatılan ve Yeniden Başlatılan Backend Sunucusu (inter=1000ms, fall=2, rise=2)")
    ax.legend()
    save_fig(charts_dir, "07_saglik_kontrolu_tepki.png")

    # 8. Ag gecikmesinin (tc netem) performansa etkisi
    net_df = pd.read_csv(results_dir / "network_netem_summary.csv")
    net_conds = ["netem_none", "netem_delay50", "netem_delay100", "netem_loss1"]
    net_names = ["Normal Ağ\n(0 ms)", "50 ms\nGecikme", "100 ms\nGecikme", "%1 Paket\nKaybı"]
    plot_grouped_metric(
        net_df, net_conds, net_names, "p99_latency_ms_mean", "p99_latency_ms_std",
        "tc netem Ağ Koşullarının p99 Gecikmeye Etkisi", "p99 Gecikme (ms)",
        charts_dir, "08_ag_gecikmesi_etkisi.png",
    )
    print(f"[OK] 8 grafik uretildi: {charts_dir}")


if __name__ == "__main__":
    main()
