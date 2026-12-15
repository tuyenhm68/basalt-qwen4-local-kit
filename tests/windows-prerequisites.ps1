$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '..\windows'
$fixture = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("Basalt test " + [guid]::NewGuid()))
$oldProfile = $env:USERPROFILE
try {
    $env:USERPROFILE = $fixture.FullName
    $installer = Join-Path $fixture.FullName 'Install-Basalt-Windows.ps1'
    Copy-Item (Join-Path $source 'Install-Basalt-Windows.ps1') $installer
    'param([switch]$Optional) if ($state.conda) { "conda.exe" }' | Set-Content (Join-Path $fixture.FullName 'Find-Conda.ps1')
    function nvidia-smi.exe { 'RTX 3090, 24576, 8.6, 590.00' }
    function nvidia-smi { nvidia-smi.exe }
    function Get-CimInstance { [pscustomobject]@{ TotalVisibleMemorySize = 32MB } }
    function Invoke-WebRequest {
        param($Uri,$OutFile,[switch]$UseBasicParsing)
        $state.downloads++
        if ($state.interrupt -and $state.downloads -eq 1) { throw 'Network interrupted' }
        $state.url = $Uri
        $state.file = $OutFile
        'mock' | Set-Content -LiteralPath $OutFile
    }
    function Get-AuthenticodeSignature {
        $cert = New-Object psobject
        $cert | Add-Member ScriptMethod GetNameInfo {
            if ($state.wrong) { return 'Other' }
            if ($state.url -like 'https://aka.ms/*') { return 'Microsoft Corporation' }
            return 'Anaconda, Inc.'
        }
        [pscustomobject]@{ Status=$state.status; SignerCertificate=$cert }
    }
    function Start-Process {
        param($FilePath,$ArgumentList,[switch]$Wait,[switch]$PassThru,$WindowStyle)
        $state.calls++
        if ($ArgumentList -like '/install *') { $state.vc = $true }
        elseif ($ArgumentList.EndsWith("/D=$env:USERPROFILE\miniconda3")) { $state.conda = $true }
        else { throw 'Unexpected arguments' }
        [pscustomobject]@{ ExitCode=$state.code }
    }
    $state = @{ downloads=0 }
    . $installer -CheckOnly -InstallDir $fixture.FullName 6>$null
    if ($state.downloads) { throw 'CheckOnly downloaded a file' }
    function Test-VCRuntimeX64 { $state.vc }
    foreach ($vc in $true,$false) {
        foreach ($conda in $true,$false) {
            $state = @{ vc=$vc; conda=$conda; calls=0; downloads=0; status='Valid'; code=0 }
            Initialize-BasaltPrerequisites -Preview 6>$null
            if ($state.downloads) { throw 'Preview downloaded a file' }
            Initialize-BasaltPrerequisites 6>$null
            Initialize-BasaltPrerequisites 6>$null
            if ($state.calls -ne (2 - [int]$vc - [int]$conda) -or $state.calls -ne $state.downloads) { throw 'Wrong install count' }
            "PASS VC=$vc Conda=$conda"
        }
    }
    function Start-Sleep {}
    $state = @{ status='Valid'; calls=0; downloads=0; interrupt=$true; code=0; conda=$true }
    Initialize-BasaltPrerequisites 6>$null 3>$null
    if ($state.calls -ne 1 -or $state.downloads -ne 2) { throw 'Prerequisite retry failed' }
    'PASS interrupted prerequisite download'
    foreach ($case in 'signature','publisher','restart','failure') {
        $state = @{ status='Valid'; calls=0; code=0 }
        if ($case -eq 'signature') { $state.status='NotSigned' }
        if ($case -eq 'publisher') { $state.wrong=$true }
        if ($case -eq 'restart') { $state.code=3010 }
        if ($case -eq 'failure') { $state.code=1 }
        $failed = $false
        try { Initialize-BasaltPrerequisites 6>$null } catch { $failed=$true }
        if (!$failed -or $state.calls -ne [int]($state.code -ne 0) -or (Test-Path $state.file)) { throw "Failed $case" }
        "PASS $case"
    }
} finally {
    $env:USERPROFILE = $oldProfile
    if ($fixture.Parent.FullName -eq (Get-Item $env:TEMP).FullName -and $fixture.Name -like 'Basalt test *') {
        Remove-Item -LiteralPath $fixture.FullName -Recurse -Force
    }
}
