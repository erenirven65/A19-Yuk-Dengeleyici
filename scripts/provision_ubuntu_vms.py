"""
Host Script: Provisions A19-Router, A19-Server1, A19-Server2, and A19-Client1
from the official SHA256-verified Ubuntu Server 24.04 LTS cloud image
(D:\\A19-ISOs\\noble-server-cloudimg-amd64.vmdk) and attaches per-VM NoCloud CIDATA ISOs.
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

VBOX = r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
CLOUD_VMDK = Path(r"D:\A19-ISOs\noble-server-cloudimg-amd64.vmdk")
VM_BASE = Path(r"D:\A19-VMs")
ISO_DIR = Path(r"D:\A19-ISOs")

VMS = [
    ("A19-Router", "a19-router", 768, 1),
    ("A19-Server1", "a19-server1", 1024, 1),
    ("A19-Server2", "a19-server2", 1024, 1),
    ("A19-Client1", "a19-client1", 768, 1),
]


def run(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run([VBOX, *args], check=check, text=True, capture_output=True)


def provision_vm(vm_name: str, hostname: str, ram_mb: int, cpus: int) -> None:
    print(f"=== Provisioning {vm_name} ({hostname}, RAM={ram_mb}MB, CPUs={cpus}) ===")
    info = run(["showvminfo", vm_name, "--machinereadable"]).stdout
    if 'VMState="running"' in info:
        run(["controlvm", vm_name, "poweroff"], check=False)
        time.sleep(2)

    for port in ("0", "1", "2", "3"):
        run(["storageattach", vm_name, "--storagectl", "SATA", "--port", port, "--device", "0", "--medium", "none"], check=False)

    vdi_path = VM_BASE / vm_name / f"{vm_name}.vdi"
    if vdi_path.exists():
        run(["closemedium", "disk", str(vdi_path), "--delete"], check=False)
        if vdi_path.exists():
            vdi_path.unlink()

    run(["clonemedium", "disk", str(CLOUD_VMDK), str(vdi_path), "--format", "VDI"])
    run(["modifymedium", "disk", str(vdi_path), "--resize", "20480"])

    seed_iso = ISO_DIR / f"seed-{hostname}.iso"
    if not seed_iso.exists():
        raise FileNotFoundError(f"Missing seed ISO: {seed_iso}")

    run(["storageattach", vm_name, "--storagectl", "SATA", "--port", "0", "--device", "0", "--type", "hdd", "--medium", str(vdi_path)])
    run(["storageattach", vm_name, "--storagectl", "SATA", "--port", "1", "--device", "0", "--type", "dvddrive", "--medium", str(seed_iso)])
    run(["modifyvm", vm_name, "--memory", str(ram_mb), "--cpus", str(cpus), "--boot1", "disk", "--boot2", "none"])
    print(f"[OK] {vm_name} provisioned -> {vdi_path}")


def main() -> None:
    if not CLOUD_VMDK.exists():
        raise FileNotFoundError(f"Cloud VMDK not found: {CLOUD_VMDK}")
    for vm_name, hostname, ram_mb, cpus in VMS:
        provision_vm(vm_name, hostname, ram_mb, cpus)
    print("[ALL OK] 4 Ubuntu 24.04 LTS VMs provisioned cleanly.")


if __name__ == "__main__":
    main()
