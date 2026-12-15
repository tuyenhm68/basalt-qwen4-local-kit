$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot '..\windows\Install-Basalt-Windows.ps1'
function nvidia-smi.exe { 'RTX 5050, 8192, 12.0, 590.00' }
function nvidia-smi { nvidia-smi.exe }
function Get-CimInstance { [pscustomobject]@{ TotalVisibleMemorySize = 32MB } }
$fixture = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
try {
    $dir = Join-Path $fixture.FullName 'models test'
    . $installer -InstallDir $fixture.FullName -CheckOnly 6>$null
    $state = @{ calls = 0 }
    function Start-Sleep {}
    function curl.exe {
        $state.calls++
        $path = $args[([array]::IndexOf($args, '--output') + 1)]
        if ($args -notcontains '--continue-at') { throw 'Missing resume' }
        if ($state.calls -eq 1) {
            [IO.File]::WriteAllText($path, 'a')
            return
        }
        if ($state.calls -ne 2 -or [IO.File]::ReadAllText($path) -ne 'a') { throw 'Unexpected retry' }
        [IO.File]::AppendAllText($path, 'bc')
    }
    $digest = 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
    Receive-BasaltModel $dir demo.basalt https://example.invalid 3 $digest
    Receive-BasaltModel $dir other.basalt https://example.invalid 3 $digest
    if ($state.calls -ne 2 -or !(Test-Path "$dir\demo.basalt")) { throw 'Skip failed' }
    [IO.File]::WriteAllText("$dir\demo.basalt.part",'bad')
    Move-Item "$dir\demo.basalt" "$dir\verified.txt"
    try { Receive-BasaltModel $dir demo.basalt https://example.invalid 3 $digest; throw 'Accepted invalid hash' }
    catch { if ($_.Exception.Message -notmatch 'SHA-256') { throw } }
    if (Test-Path "$dir\demo.basalt") { throw 'Published bad file' }
    'PASS retry, skip, checksum'
} finally {
    if ($fixture.Parent.FullName -eq $env:TEMP.TrimEnd('\') -and ($fixture.Name -as [guid])) {
        Remove-Item -LiteralPath $fixture.FullName -Recurse -Force
    }
}
