# MP3 -> 16-bit mono 44.1 kHz WAV with the decoder of Windows itself (no ffmpeg needed). Windows PowerShell 5.
#   powershell -ExecutionPolicy Bypass -File Tools/Content/decode_mp3.ps1 <folder with MP3s> <out folder>
param([string]$In, [string]$Out)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Transcoding.MediaTranscoder, Windows.Media.Transcoding, ContentType = WindowsRuntime]
$null = [Windows.Media.MediaProperties.MediaEncodingProfile, Windows.Media.MediaProperties, ContentType = WindowsRuntime]
$ext = [System.WindowsRuntimeSystemExtensions].GetMethods()
$op = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$ap = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' })[0]
function Wait-Op($o, $t) { $k = $op.MakeGenericMethod($t).Invoke($null, @($o)); $null = $k.Wait(-1); $k.Result }
New-Item -ItemType Directory -Force $Out | Out-Null
$dir = Wait-Op ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Resolve-Path $Out).Path)) ([Windows.Storage.StorageFolder])
$tc = New-Object Windows.Media.Transcoding.MediaTranscoder
$n = 0
foreach ($f in Get-ChildItem $In -Filter *.mp3) {
    $src = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
    $dst = Wait-Op ($dir.CreateFileAsync($f.BaseName + '.wav', [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
    $p = [Windows.Media.MediaProperties.MediaEncodingProfile]::CreateWav([Windows.Media.MediaProperties.AudioEncodingQuality]::High)
    $p.Audio = [Windows.Media.MediaProperties.AudioEncodingProperties]::CreatePcm(44100, 1, 16)
    $r = Wait-Op ($tc.PrepareFileTranscodeAsync($src, $dst, $p)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
    if (-not $r.CanTranscode) { "FAILED $($f.Name) $($r.FailureReason)"; continue }
    $k = $ap.MakeGenericMethod([double]).Invoke($null, @($r.TranscodeAsync())); $null = $k.Wait(-1); $n++
}
"decoded $n files"
