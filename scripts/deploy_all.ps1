# Calistirilacagi Makine: Windows Ana Bilgisayar (Host)
# Amac: Kod/betikleri Router uzerinden (SSH ProxyJump) tum Ubuntu VM'lere dagitmak ve kurulum betiklerini calistirmak.
# Kullanim: .\deploy_all.ps1 -Target router|server1|server2|client1|all
[CmdletBinding()]
param([ValidateSet("router","server1","server2","client1","all")][string]$Target = "all")

$ErrorActionPreference = "Stop"
$Root    = Split-Path -Parent $PSScriptRoot          # A19-Yuk-Dengeleyici
$Secrets = Join-Path $Root ".secrets"
$SshDir  = "D:\A19-VMs\ssh"                          # ASCII yol: OpenSSH icin
New-Item -ItemType Directory -Force -Path $SshDir | Out-Null
if (Test-Path "$SshDir\a19_ed25519") {
    icacls "$SshDir\a19_ed25519" /grant:r "$($env:USERNAME):(F)" | Out-Null
}
Copy-Item (Join-Path $Secrets "a19_ed25519") "$SshDir\a19_ed25519" -Force
icacls "$SshDir\a19_ed25519" /inheritance:r /grant:r "$($env:USERNAME):(F)" | Out-Null

$cfg = @"
Host a19-router
    HostName 127.0.0.1
    Port 2221
    User a19admin
Host a19-server1
    HostName 192.168.101.5
    User a19admin
    ProxyJump a19-router
Host a19-server2
    HostName 192.168.101.6
    User a19admin
    ProxyJump a19-router
Host a19-client1
    HostName 192.168.102.5
    User a19admin
    ProxyJump a19-router
Host *
    IdentityFile D:/A19-VMs/ssh/a19_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking no
    UserKnownHostsFile D:/A19-VMs/ssh/known_hosts
    ConnectTimeout 10
    ServerAliveInterval 15
"@
Set-Content -Path "$SshDir\config" -Value $cfg -Encoding ascii
$SSH = @("-F", "$SshDir\config")

function Push([string]$hostAlias, [string[]]$files) {
    ssh @SSH $hostAlias "rm -rf /tmp/a19-deploy && mkdir -p /tmp/a19-deploy"
    if ($LASTEXITCODE -ne 0) { throw "SSH basarisiz: $hostAlias" }
    scp @SSH -q $files "${hostAlias}:/tmp/a19-deploy/"
    if ($LASTEXITCODE -ne 0) { throw "SCP basarisiz: $hostAlias" }
}
function Run([string]$hostAlias, [string]$cmd) {
    Write-Host "[$hostAlias] $cmd" -ForegroundColor Cyan
    ssh @SSH $hostAlias $cmd
    if ($LASTEXITCODE -ne 0) { throw "Komut basarisiz ($hostAlias): $cmd" }
}

$K = Join-Path $Root "1-Kod"; $S = Join-Path $Root "scripts"
$routerScripts = "set_algorithm.sh","run_benchmark.sh","run_failure_test.sh","run_network_test.sh","cleanup.sh","verify_project.sh","run_all_tests.sh","test_firewall.sh","collect_metrics.sh"

if ($Target -in "router","all") {
    $files = @("$K\haproxy\haproxy-roundrobin.cfg","$K\haproxy\haproxy-leastconn.cfg","$K\haproxy\haproxy-weighted.cfg",
               "$K\firewall\nftables.conf","$K\panel\panel.py","$K\panel\a19-panel.service",
               "$S\install_router.sh","$S\configure_haproxy.sh","$S\configure_firewall.sh","$S\bench_lib.sh",
               "$Secrets\a19_ed25519") + ($routerScripts | ForEach-Object { "$S\$_" })
    Push "a19-router" $files
    Run "a19-router" "cd /tmp/a19-deploy && sed -i 's/\r$//' *.sh *.cfg *.conf *.py *.service && sudo bash install_router.sh && sudo bash configure_haproxy.sh /tmp/a19-deploy && sudo bash configure_firewall.sh /tmp/a19-deploy/nftables.conf"
    Run "a19-router" "cd /tmp/a19-deploy && for f in $($routerScripts -join ' '); do sudo install -m 755 `$f /usr/local/bin/`$f; done && sudo mkdir -p /usr/local/lib/a19 && sudo install -m 644 bench_lib.sh /usr/local/lib/a19/ && sudo install -d -m 700 /root/.ssh && sudo install -m 600 a19_ed25519 /root/.ssh/a19_ed25519 && rm -f a19_ed25519"
}

foreach ($n in 1,2) {
    if ($Target -in "server$n","all") {
        $files = @("$K\backend\app.py","$K\backend\requirements.txt","$K\backend\a19-backend.server$n.service",
                   "$K\systemd\a19-backup.service","$K\systemd\a19-backup.timer",
                   "$S\install_server$n.sh","$S\backup.sh","$S\restore_backup.sh","$S\collect_metrics.sh","$Secrets\a19_ed25519")
        Push "a19-server$n" $files
        Run "a19-server$n" "cd /tmp/a19-deploy && sed -i 's/\r$//' *.sh *.py *.service *.timer *.txt && sudo install -d -m 700 /root/.ssh && sudo install -m 600 a19_ed25519 /root/.ssh/a19_ed25519 && rm -f a19_ed25519 && sudo install -m 755 collect_metrics.sh /usr/local/bin/collect_metrics.sh && sudo bash install_server$n.sh"
    }
}

if ($Target -in "client1","all") {
    Push "a19-client1" @("$S\install_client1.sh","$S\wrk_report.lua")
    Run "a19-client1" "cd /tmp/a19-deploy && sed -i 's/\r$//' *.sh *.lua && sudo bash install_client1.sh && sudo install -m 644 wrk_report.lua /opt/a19-tests/wrk_report.lua"
}
Write-Host "[OK] Dagitim tamamlandi: $Target" -ForegroundColor Green
