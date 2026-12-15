$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot '..\windows\Install-Basalt-Windows.ps1'
function nvidia-smi.exe { $row }
function nvidia-smi { $row }
function Get-CimInstance { [pscustomobject]@{ TotalVisibleMemorySize = 32MB } }
foreach ($case in @(
    '3050 4096 8.6 Basalt-Ampere 8192',
    '3060 12288 8.6 Basalt-Ampere 32768',
    '3090 24576 8.6 Basalt-Ampere 204800',
    '4060 8192 8.9 Basalt-Ada 16384',
    '4070 12288 8.9 Basalt-Ada 32768',
    '4080 16384 8.9 Basalt-Ada 65536',
    '4090 24576 8.9 Basalt-Ada 204800',
    '5050 8192 12.0 jesdga95/basalt 32768',
    '5060 8192 12.0 jesdga95/basalt 32768',
    '5070 12288 12.0 jesdga95/basalt 32768',
    '5080 16384 12.0 jesdga95/basalt 65536',
    '5090 32768 12.0 jesdga95/basalt 204800'
)) {
    $gpu,$memory,$cc,$repo,$ctx = $case.Split(' ')
    $row = "GeForce RTX $gpu, $memory, $cc, 590.00"
    $output = & $installer -CheckOnly -InstallDir $PSScriptRoot 6>&1 3>&1 | Out-String
    if ($output -notmatch $repo -or $output -notmatch "$ctx tokens" -or $output -notmatch 'ple-io direct') { throw $output }
    $pack = if ($cc -eq '8.6') { 'Heretic-Q4_K_S-MTP.basalt' } else { 'Qwen4-35B-A3B-NVFP4.basalt' }
    if (!$output.Contains($pack)) { throw "Wrong pack on RTX $gpu" }
    Write-Output "PASS RTX $gpu"
}
foreach ($row in 'RTX 5050, 8192, 12.0, 570.01','Unknown, 8192, 7.5, 590.00') {
    $failed = $false
    try { & $installer -CheckOnly -InstallDir $PSScriptRoot 6>$null }
    catch { $failed = $true }
    if (!$failed) { throw "Unexpected acceptance of $row" }
    Write-Output "PASS rejected $row"
}
