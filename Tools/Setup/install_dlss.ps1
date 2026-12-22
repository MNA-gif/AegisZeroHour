# GDD 19.10 - installs NVIDIA's DLSS plugin for UE 5.8 into Plugins/NVIDIA (outside git).
#
# Why a script: the NVIDIA RTX SDKs License lets a finished game ship the DLSS files, but not a source repository. So every member
# downloads the plugin from NVIDIA and accepts NVIDIA's licence on their own PC. Without it the game uses TSR; nothing breaks.
#
#   powershell -ExecutionPolicy Bypass -File Tools\Setup\install_dlss.ps1                 download (1.17 GB) + install
#   powershell -ExecutionPolicy Bypass -File Tools\Setup\install_dlss.ps1 -Zip <file>     use a zip that is already here
#
# Close the editor first. Uninstall: move Plugins\NVIDIA away.
param([string]$Zip = "")

$ErrorActionPreference = "Stop"
$Url = "https://developer.nvidia.com/downloads/assets/gameworks/downloads/secure/dlss/ue-dlss-5.8/8.9.0/2026.10.16_ue5.8_dlss4.5plugin_v8.9.0.zip"
$Size = 1166608575
$Project = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Target = Join-Path $Project "Plugins\NVIDIA"
$Wanted = @("DLSS", "StreamlineNGXCommon")   # super resolution + DLAA; Reflex comes with the engine

if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw "Close the Unreal editor first." }

if (-not $Zip) {
    $Zip = Join-Path $env:TEMP "aegis_dlss_8.9.0.zip"
    if (-not (Test-Path $Zip) -or (Get-Item $Zip).Length -ne $Size) {
        Write-Host "Downloading the DLSS plugin 8.9.0 from developer.nvidia.com (1.17 GB) ..."
        # A dropped connection goes on from the part that is already here (also when the script is started again).
        if ((Test-Path $Zip) -and (Get-Item $Zip).Length -gt $Size) { Move-Item -Force $Zip "$Zip.bad" }
        for ($Try = 1; $Try -le 20; $Try++) {
            & curl.exe -L --fail --connect-timeout 20 --speed-limit 1000 --speed-time 30 -C - -o $Zip $Url
            if ((Test-Path $Zip) -and (Get-Item $Zip).Length -eq $Size) { break }
            Write-Host "Connection lost, try $Try of 20: going on from where it stopped ..."
            Start-Sleep -Seconds 3
        }
        if (-not (Test-Path $Zip) -or (Get-Item $Zip).Length -ne $Size) { throw "Download failed. Get the UE 5.8 plugin from https://developer.nvidia.com/rtx/dlss/get-started and pass it with -Zip." }
    }
}
$Zip = (Resolve-Path $Zip).Path

# The licence comes first: it must be read and accepted by the person at this PC.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive = [System.IO.Compression.ZipFile]::OpenRead($Zip)
try {
    $Entry = $Archive.Entries | Where-Object { $_.FullName -like "Plugins/DLSS/Source/ThirdParty/NGX/LICENSE.txt" } | Select-Object -First 1
    if (-not $Entry) { throw "This zip is not the NVIDIA DLSS plugin." }
    $Licence = Join-Path $env:TEMP "aegis_dlss_LICENSE.txt"
    [System.IO.Compression.ZipFileExtensions]::ExtractToFile($Entry, $Licence, $true)
} finally { $Archive.Dispose() }
Write-Host ""
Write-Host "NVIDIA RTX SDKs License: $Licence"
Start-Process notepad.exe $Licence
$Answer = Read-Host "Read the licence in the window that opened. Type ACCEPT if you accept it"
if ($Answer -cne "ACCEPT") { Write-Host "Nothing was installed."; exit 1 }

New-Item -ItemType Directory -Force $Target | Out-Null
foreach ($Name in $Wanted) {
    & "$env:SystemRoot\System32\tar.exe" -xf $Zip -C $Target --strip-components 1 "Plugins/$Name"
    if ($LASTEXITCODE -ne 0) { throw "Could not unpack $Name." }
}
Write-Host "Installed in $Target. Build the project, start the game: SETTINGS > VIDEO > UPSCALING."
