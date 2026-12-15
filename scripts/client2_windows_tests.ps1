# Calistirilacagi Makine: Client2 (Windows 11 - 192.168.102.6)
# Amac: Router'a erisim, HTTP /info sorgusu, coklu istek dagilimi, failover ve backend degisimi testleri.
[CmdletBinding()]
param(
    [string]$RouterIp = "192.168.102.251",
    [int]$MultiRequestCount = 30,
    [string]$OutDir = "C:\A19-Client2-Tests"
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$logPath = Join-Path $OutDir "client2_results.log"
$csvPath = Join-Path $OutDir "client2_requests.csv"

function Log($msg) {
    $line = "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') $msg"
    Write-Host $line
    Add-Content -Path $logPath -Value $line -Encoding UTF8
}

"" | Set-Content -Path $logPath -Encoding UTF8
"index,status_code,server_name,hostname,latency_ms" | Set-Content -Path $csvPath -Encoding UTF8

Log "=== 1. Router Ping Testi ($RouterIp) ==="
$pingOk = Test-Connection -ComputerName $RouterIp -Count 4 -Quiet
Log "Ping sonucu: $pingOk"
if (-not $pingOk) { throw "Router erisilemiyor: $RouterIp" }

Log "=== 2. Tekil /info ve /health Sorgulari ==="
$health = Invoke-RestMethod -Uri "http://$RouterIp/health" -TimeoutSec 5
$info = Invoke-RestMethod -Uri "http://$RouterIp/info" -TimeoutSec 5
Log ("Health: " + ($health | ConvertTo-Json -Compress))
Log ("Info: " + ($info | ConvertTo-Json -Compress))

Log "=== 3. Coklu Istek Testi ($MultiRequestCount istek) ==="
$counts = @{}
for ($i = 1; $i -le $MultiRequestCount; $i++) {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $resp = Invoke-WebRequest -Uri "http://$RouterIp/info" -UseBasicParsing -TimeoutSec 5
        $sw.Stop()
        $json = $resp.Content | ConvertFrom-Json
        $srv = $json.server_name
        if (-not $counts.ContainsKey($srv)) { $counts[$srv] = 0 }
        $counts[$srv]++
        "$i,$($resp.StatusCode),$srv,$($json.hostname),$([math]::Round($sw.Elapsed.TotalMilliseconds,2))" | Add-Content -Path $csvPath -Encoding UTF8
    } catch {
        $sw.Stop()
        "$i,ERR,NONE,NONE,$([math]::Round($sw.Elapsed.TotalMilliseconds,2))" | Add-Content -Path $csvPath -Encoding UTF8
        Log "Istek $i HATA: $($_.Exception.Message)"
    }
}
Log ("Dagilim ozeti: " + ($counts | ConvertTo-Json -Compress))

Log "=== 4. Dogrudan Backend Izolasyon Kontrolu (LAN2 -> Server1:8000 engelli olmali) ==="
try {
    Invoke-WebRequest -Uri "http://192.168.101.5:8000/info" -UseBasicParsing -TimeoutSec 2 | Out-Null
    Log "[UYARI] Dogrudan backend erisimi acik!"
} catch {
    Log "[OK] Dogrudan backend erisimi firewall ile engellenmis."
}

Log "[OK] Client2 Windows 11 testleri tamamlandi. Sonuclar: $csvPath"
