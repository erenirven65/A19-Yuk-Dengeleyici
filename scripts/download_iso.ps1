# Calistirilacagi Makine: Windows Ana Bilgisayar (Host)
# Amac: Resmi Ubuntu Server 24.04 LTS ISO dosyasini indirmek, SHA256 dogrulamasi yapmak ve Windows 11 ISO varligini kontrol etmek.
[CmdletBinding()]
param(
    [string]$IsoDir = "D:\A19-ISOs"
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $IsoDir | Out-Null

$ubuntuBaseUrl = "https://releases.ubuntu.com/24.04.5"
$ubuntuIsoName = "ubuntu-24.04.5-live-server-amd64.iso"
$ubuntuIsoPath = Join-Path $IsoDir $ubuntuIsoName
$shaUrl = "$ubuntuBaseUrl/SHA256SUMS"
$shaPath = Join-Path $IsoDir "SHA256SUMS"

Write-Host "=== SHA256SUMS indiriliyor ===" -ForegroundColor Cyan
curl.exe -L --fail -o $shaPath $shaUrl

$expectedLine = Get-Content $shaPath | Where-Object { $_ -match [regex]::Escape($ubuntuIsoName) } | Select-Object -First 1
if (-not $expectedLine) {
    throw "SHA256SUMS icerisinde $ubuntuIsoName bulunamadi."
}
$expectedHash = ($expectedLine -split "\s+")[0].ToUpperInvariant()
Write-Host "Beklenen Ubuntu SHA256: $expectedHash"

if (-not (Test-Path $ubuntuIsoPath)) {
    Write-Host "=== Ubuntu Server 24.04.5 ISO indiriliyor ===" -ForegroundColor Cyan
    curl.exe -L --fail --retry 3 -C - -o $ubuntuIsoPath "$ubuntuBaseUrl/$ubuntuIsoName"
}

Write-Host "=== Ubuntu ISO SHA256 dogrulaniyor ===" -ForegroundColor Cyan
$actualHash = (Get-FileHash -Path $ubuntuIsoPath -Algorithm SHA256).Hash.ToUpperInvariant()
if ($actualHash -ne $expectedHash) {
    throw "SHA256 eslesmedi! Beklenen=$expectedHash, Bulunan=$actualHash"
}
Write-Host "[OK] Ubuntu ISO SHA256 dogrulandi: $actualHash" -ForegroundColor Green

# Windows 11 ISO kontrolu (Microsoft resmi sayfasindan indirilir: https://www.microsoft.com/software-download/windows11)
$winIso = Get-ChildItem -Path $IsoDir -Filter "*Win11*.iso" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $winIso) {
    $winIso = Get-ChildItem -Path ([Environment]::GetFolderPath("UserProfile") + "\Downloads") -Filter "*Win11*.iso" -ErrorAction SilentlyContinue | Select-Object -First 1
}
if ($winIso) {
    Write-Host "[OK] Windows 11 ISO bulundu: $($winIso.FullName)" -ForegroundColor Green
} else {
    Write-Warning "Windows 11 ISO bulunamadi. Lutfen https://www.microsoft.com/software-download/windows11 adresinden indirip $IsoDir\Win11.iso olarak kaydedin."
}
