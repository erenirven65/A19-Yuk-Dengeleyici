"""
A19 - Zorunlu 5-VM Ag Topolojisi ve Sistem Mimarisi Semasini PNG olarak uretir.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

plt.rcParams["font.family"] = "DejaVu Sans"


def draw_box(ax, x, y, w, h, title, lines, color="#eff6ff", edge="#1d4ed8"):
    rect = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=color, edgecolor=edge, linewidth=2
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h - 0.035, title, ha="center", va="top", fontsize=10, fontweight="bold", color="#0f172a")
    ax.text(x + w / 2, y + h / 2 - 0.015, "\n".join(lines), ha="center", va="center", fontsize=8, color="#334155")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out_dirs = [root / "diagrams", root / "2-Rapor" / "charts"]
    for d in out_dirs:
        d.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "A19 - Yuk Dengeleyici Sistem Mimarisi ve 5-VM Ag Topolojisi",
            ha="center", va="top", fontsize=13, fontweight="bold", color="#0f172a")

    # Internet / NAT
    draw_box(ax, 0.39, 0.80, 0.22, 0.10, "VirtualBox NAT / Internet", ["Adaptör 1 (DHCP)", "Yalnizca Router erisir"], "#f1f5f9", "#64748b")

    # Router
    draw_box(ax, 0.34, 0.44, 0.32, 0.25, "ROUTER (Ubuntu 24.04 LTS)", [
        "Adaptör 1: NAT (DHCP) | Adaptör 2: LAN1 (192.168.101.251/24)",
        "Adaptör 3: LAN2 (192.168.102.251/24)",
        "HAProxy (Port 80, 8404) + Web Panel (8080)",
        "nftables (policy DROP) + NAT + tc netem + ip_forward=1"
    ], "#dbeafe", "#1d4ed8")

    # LAN1 Backend Servers
    draw_box(ax, 0.05, 0.08, 0.26, 0.22, "SERVER1 (Ubuntu 24.04)", [
        "LAN1: 192.168.101.5/24",
        "GW: 192.168.101.251",
        "FastAPI + Uvicorn (:8000)",
        "systemd (User=a19app, CPU=100%)"
    ], "#dcfce7", "#15803d")

    draw_box(ax, 0.37, 0.08, 0.26, 0.22, "SERVER2 (Ubuntu 24.04)", [
        "LAN1: 192.168.101.6/24",
        "GW: 192.168.101.251",
        "FastAPI + Uvicorn (:8000)",
        "CPUQuota=%30 + Yedekleme Hedefi"
    ], "#fef3c7", "#b45309")

    # LAN2 Clients
    draw_box(ax, 0.70, 0.56, 0.26, 0.20, "CLIENT1 (Ubuntu 24.04)", [
        "LAN2: 192.168.102.5/24",
        "GW: 192.168.102.251",
        "wrk / ab / curl yuk testleri"
    ], "#f3e8ff", "#7e22ce")

    draw_box(ax, 0.70, 0.24, 0.26, 0.22, "CLIENT2 (Windows 11)", [
        "LAN2: 192.168.102.6/24",
        "GW: 192.168.102.251",
        "TPM 2.0 + UEFI + Secure Boot",
        "PowerShell HTTP & failover testleri"
    ], "#ffe4e6", "#be123c")

    # Connections
    ax.annotate("", xy=(0.50, 0.80), xytext=(0.50, 0.69), arrowprops=dict(arrowstyle="<->", lw=2, color="#475569"))
    ax.annotate("", xy=(0.18, 0.30), xytext=(0.42, 0.44), arrowprops=dict(arrowstyle="<->", lw=2, color="#15803d"))
    ax.annotate("", xy=(0.50, 0.30), xytext=(0.50, 0.44), arrowprops=dict(arrowstyle="<->", lw=2, color="#b45309"))
    ax.annotate("", xy=(0.31, 0.19), xytext=(0.37, 0.19), arrowprops=dict(arrowstyle="->", lw=1.8, ls="--", color="#0f766e"))
    ax.text(0.34, 0.21, "rsync\nbackup", ha="center", va="bottom", fontsize=7.5, color="#0f766e")

    ax.annotate("", xy=(0.70, 0.66), xytext=(0.66, 0.60), arrowprops=dict(arrowstyle="<->", lw=2, color="#7e22ce"))
    ax.annotate("", xy=(0.70, 0.35), xytext=(0.66, 0.50), arrowprops=dict(arrowstyle="<->", lw=2, color="#be123c"))

    ax.text(0.24, 0.39, "Internal Network: LAN1\n(192.168.101.0/24)", fontsize=8, fontweight="bold", color="#166534")
    ax.text(0.67, 0.48, "Internal Network: LAN2\n(192.168.102.0/24)", fontsize=8, fontweight="bold", color="#6b21a8")

    plt.tight_layout()
    for d in out_dirs:
        plt.savefig(d / "mimari_sema.png", dpi=200)
    plt.close()
    print("[OK] Mimari sema uretildi.")


if __name__ == "__main__":
    main()
