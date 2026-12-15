"""
Host Script: Builds per-VM cloud-init (NoCloud CIDATA) ISOs in D:\\A19-ISOs
Reads VM MAC addresses from VBoxManage and SSH public key from .secrets/.
No credentials are hardcoded in this script or committed to Git.
"""

from __future__ import annotations

import os
import re
import secrets
import string
import subprocess
from pathlib import Path

import pycdlib

VBOX = r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
REPO_ROOT = Path(__file__).resolve().parent.parent
SECRETS_DIR = REPO_ROOT / ".secrets"
ISO_DIR = Path(r"D:\A19-ISOs")


def get_vm_macs(vm_name: str) -> dict[int, str]:
    out = subprocess.check_output(
        [VBOX, "showvminfo", vm_name, "--machinereadable"], text=True, encoding="utf-8"
    )
    macs: dict[int, str] = {}
    for m in re.finditer(r'macaddress(\d+)="([0-9A-Fa-f]{12})"', out):
        idx = int(m.group(1))
        raw = m.group(2).lower()
        macs[idx] = ":".join(raw[i : i + 2] for i in range(0, 12, 2))
    return macs


def ensure_local_password() -> tuple[str, str]:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    pw_file = SECRETS_DIR / "vm_console_password.txt"
    if pw_file.exists():
        pw = pw_file.read_text(encoding="utf-8").strip()
    else:
        alphabet = string.ascii_letters + string.digits
        pw = "".join(secrets.choice(alphabet) for _ in range(18))
        pw_file.write_text(pw + "\n", encoding="utf-8")

    openssl = r"D:\Yeni klasör\Library\bin\openssl.exe"
    pw_hash = subprocess.check_output(
        [openssl, "passwd", "-6", "-stdin"], input=pw + "\n", text=True, encoding="utf-8"
    ).strip()
    return pw, pw_hash


def build_network_config_v2(vm_name: str, macs: dict[int, str]) -> str:
    if vm_name == "A19-Router":
        return f"""version: 2
ethernets:
  nic1_wan:
    match:
      macaddress: "{macs[1]}"
    set-name: enp0s3
    dhcp4: true
  nic2_lan1:
    match:
      macaddress: "{macs[2]}"
    set-name: enp0s8
    addresses:
      - 192.168.101.251/24
  nic3_lan2:
    match:
      macaddress: "{macs[3]}"
    set-name: enp0s9
    addresses:
      - 192.168.102.251/24
"""
    ip_map = {
        "A19-Server1": ("192.168.101.5/24", "192.168.101.251"),
        "A19-Server2": ("192.168.101.6/24", "192.168.101.251"),
        "A19-Client1": ("192.168.102.5/24", "192.168.102.251"),
    }
    addr, gw = ip_map[vm_name]
    return f"""version: 2
ethernets:
  nic1_lan:
    match:
      macaddress: "{macs[1]}"
    set-name: enp0s3
    addresses:
      - {addr}
    routes:
      - to: default
        via: {gw}
    nameservers:
      addresses: [8.8.8.8, 1.1.1.1]
"""


def create_seed_iso(vm_name: str, hostname: str, pubkey: str, pw_hash: str) -> Path:
    macs = get_vm_macs(vm_name)
    net_cfg = build_network_config_v2(vm_name, macs)

    user_data = f"""#cloud-config
hostname: {hostname}
fqdn: {hostname}.a19.local
manage_etc_hosts: true
ssh_pwauth: true
users:
  - name: a19admin
    gecos: A19 Systems Admin
    groups: [adm, sudo]
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
    lock_passwd: false
    passwd: "{pw_hash}"
    ssh_authorized_keys:
      - {pubkey}
growpart:
  mode: auto
  devices: ['/']
  ignore_growroot_disabled: false
resize_rootfs: true
runcmd:
  - systemctl enable --now ssh
"""

    meta_data = f"instance-id: {hostname}-v2\nlocal-hostname: {hostname}\n"

    ISO_DIR.mkdir(parents=True, exist_ok=True)
    out_iso = ISO_DIR / f"seed-{hostname}.iso"
    if out_iso.exists():
        out_iso.unlink()

    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, joliet=3, rock_ridge="1.09", vol_ident="CIDATA")

    ud_bytes = user_data.encode("utf-8")
    md_bytes = meta_data.encode("utf-8")
    nc_bytes = net_cfg.encode("utf-8")

    import io
    iso.add_fp(io.BytesIO(ud_bytes), len(ud_bytes), "/USERDATA.;1", rr_name="user-data", joliet_path="/user-data")
    iso.add_fp(io.BytesIO(md_bytes), len(md_bytes), "/METADATA.;1", rr_name="meta-data", joliet_path="/meta-data")
    iso.add_fp(io.BytesIO(nc_bytes), len(nc_bytes), "/NETCFG.;1", rr_name="network-config", joliet_path="/network-config")
    iso.write(str(out_iso))
    iso.close()
    return out_iso


def main() -> None:
    pub_file = SECRETS_DIR / "a19_ed25519.pub"
    if not pub_file.exists():
        raise FileNotFoundError(f"SSH public key missing: {pub_file}")
    pubkey = pub_file.read_text(encoding="utf-8").strip()
    _, pw_hash = ensure_local_password()

    vms = [
        ("A19-Router", "a19-router"),
        ("A19-Server1", "a19-server1"),
        ("A19-Server2", "a19-server2"),
        ("A19-Client1", "a19-client1"),
    ]
    for vm_name, host in vms:
        p = create_seed_iso(vm_name, host, pubkey, pw_hash)
        print(f"[OK] Seed ISO olusturuldu: {p}")


if __name__ == "__main__":
    main()
