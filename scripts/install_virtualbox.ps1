# Calistirilacagi Makine: Windows Ana Bilgisayar (Host)
# Amac: Sanallastirma destegini, Hyper-V cakismalarini ve Oracle VirtualBox kurulumunu kontrol etmek / kurmak.
[CmdletBinding()]
param(
    [switch]$InstallIfMissing = $false
)

$ErrorActionPreference = "Stop"

Write-Host "=== A19 VirtualBox ve Sanallastirma Kontrolu ===" -ForegroundColor Cyan

# 1. VirtualBox kontrolu
$vboxExe = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
if (Test-Path $vboxExe) {
    $ver = & $vboxExe --version
    Write-Host "[OK] VirtualBox kurulu: $ver" -ForegroundColor Green
    $hostInfo = & $vboxExe list hostinfo
    $hwVirt = ($hostInfo | Select-String "Processor supports HW virtualization").ToString()
    $memAvail = ($hostInfo | Select-String "Memory available").ToString()
    Write-Host "[INFO] $hwVirt"
    Write-Host "[INFO] $memAvail"
} else {
    Write-Warning "VirtualBox kurulu degil."
    if ($InstallIfMissing) {
        Write-Host "Resmi VirtualBox indirme adresi: https://www.virtualbox.org/wiki/Downloads"
        winget install --id Oracle.VirtualBox --source winget --accept-package-agreements --accept-source-agreements
    } else {
        Write-Host "Kurulum icin -InstallIfMissing parametresi ile calistirin veya https://www.virtualbox.org/wiki/Downloads adresinden indirin."
        exit 1
    }
}

# 2. Hypervisor / Hyper-V kontrolu
$cs = Get-CimInstance Win32_ComputerSystem
Write-Host "[INFO] HypervisorPresent: $($cs.HypervisorPresent) (VirtualBox 7.2 NEM destegi mevcut)"
