# Calistirilacagi Makine: Windows Ana Bilgisayar (Host)
# Amac: Zorunlu 5-VM ag topolojisini (NAT + LAN1 + LAN2) yapilandirmak.
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$vbox = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
if (-not (Test-Path $vbox)) { throw "VBoxManage bulunamadi: $vbox" }

Write-Host "=== Sanal Ag Topolojisi Yapilandiriliyor ===" -ForegroundColor Cyan

# Router: NIC1 = NAT (SSH port yonlendirmeli), NIC2 = Internal LAN1, NIC3 = Internal LAN2
& $vbox modifyvm "A19-Router" --nic1 nat --nictype1 82540EM --cableconnected1 on
$vmInfo = (& $vbox showvminfo "A19-Router" --machinereadable) -join "`n"
if ($vmInfo -match 'Forwarding\(\d+\)="ssh-router,') {
    & $vbox modifyvm "A19-Router" --natpf1 delete "ssh-router"
}
& $vbox modifyvm "A19-Router" --natpf1 "ssh-router,tcp,127.0.0.1,2221,,22"
& $vbox modifyvm "A19-Router" --nic2 intnet --intnet2 "LAN1" --nictype2 82540EM --cableconnected2 on
& $vbox modifyvm "A19-Router" --nic3 intnet --intnet3 "LAN2" --nictype3 82540EM --cableconnected3 on
& $vbox modifyvm "A19-Router" --nic4 none

# Server1 ve Server2: Yalnizca LAN1
foreach ($srv in @("A19-Server1", "A19-Server2")) {
    & $vbox modifyvm $srv --nic1 intnet --intnet1 "LAN1" --nictype1 82540EM --cableconnected1 on
    & $vbox modifyvm $srv --nic2 none --nic3 none --nic4 none
}

# Client1 ve Client2: Yalnizca LAN2
foreach ($cli in @("A19-Client1", "A19-Client2")) {
    & $vbox modifyvm $cli --nic1 intnet --intnet1 "LAN2" --nictype1 82540EM --cableconnected1 on
    & $vbox modifyvm $cli --nic2 none --nic3 none --nic4 none
}

Write-Host "[OK] Ag topolojisi uygulandi: Router(NAT+LAN1+LAN2), Server1/2(LAN1), Client1/2(LAN2)." -ForegroundColor Green
