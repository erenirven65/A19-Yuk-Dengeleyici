"""
Host Script: Builds an unattended Windows 11 setup ISO (D:\\A19-ISOs\\seed-a19-client2.iso)
containing autounattend.xml and client2_windows_tests.ps1.
Reads local VM password from .secrets/vm_console_password.txt (gitignored).
"""

from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

import pycdlib

REPO_ROOT = Path(__file__).resolve().parent.parent
SECRETS_DIR = REPO_ROOT / ".secrets"
ISO_DIR = Path(r"D:\A19-ISOs")


def get_local_password() -> str:
    pw_file = SECRETS_DIR / "vm_console_password.txt"
    if not pw_file.exists():
        raise FileNotFoundError(
            f"Password file missing: {pw_file}. Run build_cloud_init_isos.py first."
        )
    return pw_file.read_text(encoding="utf-8").strip()


def build_autounattend_xml(password: str) -> str:
    pw_xml = escape(password)
    template = r"""<?xml version="1.0" encoding="utf-8"?>
<unattend xmlns="urn:schemas-microsoft-com:unattend">
  <settings pass="windowsPE">
    <component name="Microsoft-Windows-International-Core-WinPE" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <SetupUILanguage>
        <UILanguage>tr-TR</UILanguage>
      </SetupUILanguage>
      <InputLocale>tr-TR</InputLocale>
      <SystemLocale>tr-TR</SystemLocale>
      <UILanguage>tr-TR</UILanguage>
      <UserLocale>tr-TR</UserLocale>
    </component>
    <component name="Microsoft-Windows-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <RunSynchronous>
        <RunSynchronousCommand wcm:action="add">
          <Order>1</Order>
          <Path>reg add HKLM\SYSTEM\Setup\LabConfig /v BypassTPMCheck /t REG_DWORD /d 1 /f</Path>
        </RunSynchronousCommand>
        <RunSynchronousCommand wcm:action="add">
          <Order>2</Order>
          <Path>reg add HKLM\SYSTEM\Setup\LabConfig /v BypassSecureBootCheck /t REG_DWORD /d 1 /f</Path>
        </RunSynchronousCommand>
        <RunSynchronousCommand wcm:action="add">
          <Order>3</Order>
          <Path>reg add HKLM\SYSTEM\Setup\LabConfig /v BypassCPUCheck /t REG_DWORD /d 1 /f</Path>
        </RunSynchronousCommand>
      </RunSynchronous>
      <DiskConfiguration>
        <Disk wcm:action="add" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
          <CreatePartitions>
            <CreatePartition wcm:action="add">
              <Order>1</Order>
              <Size>300</Size>
              <Type>EFI</Type>
            </CreatePartition>
            <CreatePartition wcm:action="add">
              <Order>2</Order>
              <Size>128</Size>
              <Type>MSR</Type>
            </CreatePartition>
            <CreatePartition wcm:action="add">
              <Order>3</Order>
              <Extend>true</Extend>
              <Type>Primary</Type>
            </CreatePartition>
          </CreatePartitions>
          <ModifyPartitions>
            <ModifyPartition wcm:action="add">
              <Order>1</Order>
              <PartitionID>1</PartitionID>
              <Format>FAT32</Format>
              <Label>System</Label>
            </ModifyPartition>
            <ModifyPartition wcm:action="add">
              <Order>2</Order>
              <PartitionID>2</PartitionID>
            </ModifyPartition>
            <ModifyPartition wcm:action="add">
              <Order>3</Order>
              <PartitionID>3</PartitionID>
              <Format>NTFS</Format>
              <Label>Windows</Label>
              <Letter>C</Letter>
            </ModifyPartition>
          </ModifyPartitions>
          <DiskID>0</DiskID>
          <WillWipeDisk>true</WillWipeDisk>
        </Disk>
      </DiskConfiguration>
      <ImageInstall>
        <OSImage>
          <InstallTo>
            <DiskID>0</DiskID>
            <PartitionID>3</PartitionID>
          </InstallTo>
        </OSImage>
      </ImageInstall>
      <UserData>
        <AcceptEula>true</AcceptEula>
        <FullName>A19 Student</FullName>
        <Organization>BMU1301</Organization>
        <ProductKey>
          <Key>VK7JG-NPHTM-C97JM-9MPGT-3V66T</Key>
          <WillShowUI>Never</WillShowUI>
        </ProductKey>
      </UserData>
    </component>
  </settings>
  <settings pass="specialize">
    <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <ComputerName>a19-client2</ComputerName>
    </component>
    <component name="Microsoft-Windows-Deployment" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <RunSynchronous>
        <RunSynchronousCommand wcm:action="add">
          <Order>1</Order>
          <Path>reg add HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE /v BypassNRO /t REG_DWORD /d 1 /f</Path>
        </RunSynchronousCommand>
      </RunSynchronous>
    </component>
  </settings>
  <settings pass="oobeSystem">
    <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <OOBE>
        <HideEULAPage>true</HideEULAPage>
        <HideLocalAccountScreen>true</HideLocalAccountScreen>
        <HideOEMRegistrationScreen>true</HideOEMRegistrationScreen>
        <HideOnlineAccountScreens>true</HideOnlineAccountScreens>
        <HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE>
        <ProtectYourPC>3</ProtectYourPC>
      </OOBE>
      <UserAccounts>
        <LocalAccounts>
          <LocalAccount wcm:action="add">
            <Name>a19admin</Name>
            <Group>Administrators</Group>
            <Password>
              <Value>__PASSWORD__</Value>
              <PlainText>true</PlainText>
            </Password>
          </LocalAccount>
        </LocalAccounts>
      </UserAccounts>
      <AutoLogon>
        <Enabled>true</Enabled>
        <Username>a19admin</Username>
        <Password>
          <Value>__PASSWORD__</Value>
          <PlainText>true</PlainText>
        </Password>
        <LogonCount>3</LogonCount>
      </AutoLogon>
      <FirstLogonCommands>
        <SynchronousCommand wcm:action="add">
          <Order>1</Order>
          <CommandLine>powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} | ForEach-Object { New-NetIPAddress -InterfaceIndex $_.ifIndex -IPAddress 192.168.102.6 -PrefixLength 24 -DefaultGateway 192.168.102.251 -ErrorAction SilentlyContinue; Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses 8.8.8.8,1.1.1.1 }"</CommandLine>
          <Description>Configure static LAN2 IP 192.168.102.6/24</Description>
        </SynchronousCommand>
        <SynchronousCommand wcm:action="add">
          <Order>2</Order>
          <CommandLine>powershell -NoProfile -ExecutionPolicy Bypass -Command "New-Item -ItemType Directory -Force -Path C:\A19-Client2-Tests | Out-Null; Get-Volume | Where-Object {$_.DriveLetter} | ForEach-Object { $p = Join-Path ($_.DriveLetter + ':\') 'client2_windows_tests.ps1'; if (Test-Path $p) { Copy-Item $p C:\A19-Client2-Tests\client2_windows_tests.ps1 -Force } }; Set-NetFirewallRule -Name FPS-ICMP4-ERQ-In -Enabled True -ErrorAction SilentlyContinue"</CommandLine>
          <Description>Copy Client2 test script and enable ICMP ping</Description>
        </SynchronousCommand>
        <SynchronousCommand wcm:action="add">
          <Order>3</Order>
          <CommandLine>powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-Volume | Where-Object {$_.DriveLetter} | ForEach-Object { $d = $_.DriveLetter + ':\'; $ga = Join-Path $d 'VBoxWindowsAdditions.exe'; if (Test-Path $ga) { $cu = Join-Path $d 'cert\VBoxCertUtil.exe'; if (Test-Path $cu) { Get-ChildItem (Join-Path $d 'cert\*.cer') | ForEach-Object { & $cu add-trusted-publisher $_.FullName --root $_.FullName } }; Start-Process -FilePath $ga -ArgumentList '/S' -Wait } }"</CommandLine>
          <Description>Install VirtualBox Guest Additions silently</Description>
        </SynchronousCommand>
      </FirstLogonCommands>
    </component>
  </settings>
</unattend>
"""
    return template.replace("__PASSWORD__", pw_xml)


def main() -> None:
    pw = get_local_password()
    xml_text = build_autounattend_xml(pw)
    test_script = (REPO_ROOT / "scripts" / "client2_windows_tests.ps1").read_text(encoding="utf-8")

    ISO_DIR.mkdir(parents=True, exist_ok=True)
    out_iso = ISO_DIR / "seed-a19-client2.iso"
    if out_iso.exists():
        out_iso.unlink()

    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, joliet=3, rock_ridge="1.09", vol_ident="A19WIN11")
    xb = xml_text.encode("utf-8")
    sb = test_script.encode("utf-8")
    iso.add_fp(io.BytesIO(xb), len(xb), "/AUTOUNAT.XML;1", rr_name="autounattend.xml", joliet_path="/autounattend.xml")
    iso.add_fp(io.BytesIO(sb), len(sb), "/CLIENT2T.PS1;1", rr_name="client2_windows_tests.ps1", joliet_path="/client2_windows_tests.ps1")
    iso.write(str(out_iso))
    iso.close()
    print(f"[OK] Windows 11 unattended ISO olusturuldu: {out_iso}")


if __name__ == "__main__":
    main()
