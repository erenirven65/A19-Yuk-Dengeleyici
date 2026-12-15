# Calistirilacagi Makine: Windows Ana Bilgisayar (Host)
# Amac: Bes zorunlu sanal makineyi (Router, Server1, Server2, Client1, Client2) D:\A19-VMs altinda VBoxManage ile olusturmak.
[CmdletBinding()]
param(
    [string]$VmBaseDir = "D:\A19-VMs",
    [string]$IsoDir = "D:\A19-ISOs",
    [int]$RouterRamMB = 1024,
    [int]$ServerRamMB = 1024,
    [int]$Client1RamMB = 1024,
    [int]$Client2RamMB = 4096
)

$ErrorActionPreference = "Stop"
$vbox = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
if (-not (Test-Path $vbox)) { throw "VBoxManage bulunamadi: $vbox" }
New-Item -ItemType Directory -Force -Path $VmBaseDir | Out-Null

$existingVms = (& $vbox list vms) -join "`n"

function Ensure-Vm {
    param(
        [string]$Name,
        [string]$OsType,
        [int]$RamMB,
        [int]$Cpus,
        [int]$DiskMB,
        [bool]$IsWindows11 = $false
    )
    if ($existingVms -match [regex]::Escape("`"$Name`"")) {
        Write-Host "[SKIP] VM zaten mevcut: $Name" -ForegroundColor Yellow
        return
    }
    Write-Host "[CREATE] $Name (OS=$OsType, RAM=${RamMB}MB, CPU=$Cpus, Disk=${DiskMB}MB)" -ForegroundColor Cyan
    & $vbox createvm --name $Name --ostype $OsType --basefolder $VmBaseDir --register
    & $vbox modifyvm $Name --memory $RamMB --cpus $Cpus --ioapic on --acpi on --rtcuseutc on --audio-enabled off --usb off

    if ($IsWindows11) {
        & $vbox modifyvm $Name --firmware efi --tpm-type=2.0 --vram 128 --graphicscontroller vboxsvga --mouse usbtablet --keyboard usb --clipboard-mode disabled
        & $vbox modifynvram $Name inituefivarstore
        & $vbox modifynvram $Name enrollorclpk
        & $vbox modifynvram $Name enrollmssignatures
        & $vbox modifynvram $Name secureboot --enable
    } else {
        & $vbox modifyvm $Name --firmware bios --vram 16 --graphicscontroller vmsvga --boot1 disk --boot2 dvd --boot3 none --boot4 none
    }

    $vdiPath = Join-Path (Join-Path $VmBaseDir $Name) "$Name.vdi"
    & $vbox createmedium disk --filename $vdiPath --size $DiskMB --format VDI --variant Standard

    & $vbox storagectl $Name --name "SATA" --add sata --controller IntelAhci --portcount 4 --bootable on
    & $vbox storageattach $Name --storagectl "SATA" --port 0 --device 0 --type hdd --medium $vdiPath
}

Ensure-Vm -Name "A19-Router"  -OsType "Ubuntu_64"    -RamMB $RouterRamMB  -Cpus 1 -DiskMB 20480
Ensure-Vm -Name "A19-Server1" -OsType "Ubuntu_64"    -RamMB $ServerRamMB  -Cpus 1 -DiskMB 20480
Ensure-Vm -Name "A19-Server2" -OsType "Ubuntu_64"    -RamMB $ServerRamMB  -Cpus 1 -DiskMB 20480
Ensure-Vm -Name "A19-Client1" -OsType "Ubuntu_64"    -RamMB $Client1RamMB -Cpus 2 -DiskMB 20480
Ensure-Vm -Name "A19-Client2" -OsType "Windows11_64" -RamMB $Client2RamMB -Cpus 2 -DiskMB 40960 -IsWindows11 $true

Write-Host "[OK] Bes sanal makine hazirlandi." -ForegroundColor Green
