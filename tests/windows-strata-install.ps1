$ErrorActionPreference = 'Stop'
$root = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$originalLocal = $env:LOCALAPPDATA
$originalPrograms = $env:ProgramFiles
$source = Join-Path $PSScriptRoot '..\windows'
# Keep the installer and real WScript shortcuts inside an isolated test directory.
function nvidia-smi.exe { 'RTX 4070, 12288, 8.9, 590.00' }
function nvidia-smi { nvidia-smi.exe }
function Get-CimInstance { [pscustomobject]@{ TotalVisibleMemorySize = 32MB } }
function conda {
    $global:LASTEXITCODE = 0
    if ($args[0] -eq 'env') { '{"envs":["C:/envs/basalt"]}' }
    elseif ($args[0] -eq 'run') { 'MockEnvPython' }
    else { throw 'Unexpected Conda call' }
}
function MockEnvPython { if ("$args" -like '*sysconfig*') { $fixture } }
try {
    $fixture = $root.FullName
    $env:LOCALAPPDATA = Join-Path $fixture 'Local'
    $env:ProgramFiles = Join-Path $fixture 'Program Files'
    $dest = Join-Path $fixture 'Basalt Test'
    $launcher = Join-Path $fixture 'Install-StrataLauncher.ps1'
    $installer = Join-Path $fixture 'Install-Basalt-Windows.ps1'
    Copy-Item -LiteralPath (Join-Path $source 'Install-Basalt-Windows.ps1') -Destination $fixture
    Copy-Item -LiteralPath (Join-Path $source 'Start-Strata.ps1') -Destination $fixture
    $code = Get-Content (Join-Path $source 'Install-StrataLauncher.ps1') -Raw
    $code = $code.Replace('[Environment]::GetFolderPath($location)', '(Join-Path $env:LOCALAPPDATA $location)')
    if ($code.Contains('GetFolderPath') -or !$code.Contains('(Join-Path $env:LOCALAPPDATA $location)')) { throw 'Unsafe test path' }
    [IO.File]::WriteAllText($launcher,$code,[Text.UTF8Encoding]::new($true))
    foreach ($file in 'bin/basalt.exe','serve/server.py','models/test.basalt') {
        New-Item -ItemType File -Force -Path (Join-Path $dest $file) -Value 'mock' | Out-Null
    }
    foreach ($dll in 'cudart64_13.dll','cublas64_13.dll','cublasLt64_13.dll') {
        New-Item -ItemType File -Force -Path "$fixture/nvidia/$dll" -Value 'mock' | Out-Null
    }
    $desktop = "$env:LOCALAPPDATA\DesktopDirectory\Strata.lnk"
    $menu = "$env:LOCALAPPDATA\Programs\Strata.lnk"
    $folder = "$env:LOCALAPPDATA\Basalt-Qwen4\StrataLauncher"
    $exe = "$env:ProgramFiles\Strata\strata-desktop.exe"
    New-Item -ItemType Directory -Force -Path (Split-Path $desktop),(Split-Path $menu) | Out-Null
    & $installer -InstallDir $dest 6>$null 3>$null
    if ((Test-Path $folder) -or !(Test-Path "$dest\kit\Install-StrataLauncher.ps1")) { throw 'Missing Strata handling failed' }
    'PASS absent Strata'
    New-Item -ItemType File -Path $exe -Force | Out-Null
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($menu)
    $shortcut.TargetPath = $exe
    $shortcut.Save()
    & $installer -InstallDir $dest -SkipStrataIntegration 6>$null 3>$null
    & $installer -InstallDir $dest -CheckOnly 6>$null 3>$null
    & $installer -InstallDir $dest -ModelOnly 6>$null 3>$null
    if (Test-Path $folder) { throw 'Skip failed' }
    'PASS skip, check-only and model-only'
    foreach ($round in 1,2) {
        & $installer -InstallDir $dest 6>$null 3>$null
        foreach ($link in $menu,$desktop) {
            $argsLine = $shell.CreateShortcut($link).Arguments
            if (!$argsLine.Contains($exe) -or !$argsLine.Contains("$folder\Start-Strata.ps1")) { throw "Invalid shortcut $link" }
        }
    }
    'PASS install and reinstall'
    & "$dest\kit\Install-StrataLauncher.ps1" -Restore 6>$null
    if ((Test-Path $desktop) -or $shell.CreateShortcut($menu).TargetPath -ne $exe) { throw 'Restore failed' }
    'PASS restore'
} finally {
    $env:LOCALAPPDATA = $originalLocal
    $env:ProgramFiles = $originalPrograms
    if ($root.Parent.FullName -eq $env:TEMP.TrimEnd('\') -and ($root.Name -as [guid])) {
        Remove-Item -LiteralPath $root.FullName -Recurse -Force
    }
}
