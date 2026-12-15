[CmdletBinding()]
param(
    [string]$InstallDir,
    [string]$CondaEnvName = 'basalt',
    [string]$PythonPath,
    [switch]$CheckOnly,
    [switch]$Rollback
)
$ErrorActionPreference = 'Stop'
if (!$InstallDir) {
    $InstallDir = if (Test-Path (Join-Path $PSScriptRoot 'bin\basalt.exe')) { $PSScriptRoot } else { 'E:\basalt' }
}
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)
if ($CheckOnly -and $Rollback) { throw 'Choose -CheckOnly or -Rollback.' }
$Core = Join-Path $PSScriptRoot 'basalt_update.py'
if (!(Test-Path -LiteralPath $Core)) { $Core = Join-Path $PSScriptRoot '..\basalt_update.py' }
if (!$PythonPath) {
    $Launcher = Join-Path $InstallDir 'Start-Qwen4.bat'
    if (Test-Path -LiteralPath $Launcher) {
        $MatchPython = [regex]::Match([IO.File]::ReadAllText($Launcher), '--python\s+"([^"]+)"')
        if ($MatchPython.Success) { $PythonPath = $MatchPython.Groups[1].Value }
    }
}
if (!$PythonPath) {
    $PythonPath = (& conda run -n $CondaEnvName python -c "import sys; print(sys.executable)" | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Cannot locate Conda Python. Use -PythonPath.' }
}
$Options = @('--install-dir', $InstallDir)
if ($CheckOnly) { $Options += '--check-only' }
if ($Rollback) { $Options += '--rollback' }
& $PythonPath -B $Core @Options
if ($LASTEXITCODE -ne 0) { throw 'Basalt update did not complete. See details above.' }
