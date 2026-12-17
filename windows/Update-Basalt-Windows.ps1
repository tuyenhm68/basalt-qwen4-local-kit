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
    $InstallDir = if (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'kit\basalt_update.py')) {
        $PSScriptRoot
    } else {
        Split-Path -Parent $PSScriptRoot
    }
}
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)
if ($CheckOnly -and $Rollback) { throw 'Choose -CheckOnly or -Rollback.' }
$Core = Join-Path $PSScriptRoot 'kit\basalt_update.py'
if (!(Test-Path -LiteralPath $Core)) { $Core = Join-Path $PSScriptRoot '..\kit\basalt_update.py' }
if (!(Test-Path -LiteralPath $Core -PathType Leaf)) {
    throw 'Thieu kit\basalt_update.py. Hay chay lai install.bat tu repo day du.'
}
$Core = [IO.Path]::GetFullPath($Core)
if (!$PythonPath) {
    $Launcher = Join-Path $InstallDir 'kit\Start-Qwen4.bat'
    if (!(Test-Path -LiteralPath $Launcher)) { $Launcher = Join-Path $InstallDir 'Start-Qwen4.bat' }
    if (Test-Path -LiteralPath $Launcher) {
        $Content = [IO.File]::ReadAllText($Launcher)
        if (!$PSBoundParameters.ContainsKey('CondaEnvName')) {
            if ($Content -match '(?im)^set "BASALT_CONDA_ENV=([^"]+)"') {
                $CondaEnvName = $Matches[1]
            } elseif ($Content -match '--python\s+"([^"]+)"' -and [IO.Path]::IsPathRooted($Matches[1])) {
                $PythonPath = $Matches[1]
            }
        }
    }
}
if (!$PythonPath) {
    $PythonPath = & (Join-Path $PSScriptRoot 'Find-Conda.ps1') -EnvName $CondaEnvName
}
$Options = @('--install-dir', $InstallDir)
if ($CheckOnly) { $Options += '--check-only' }
if ($Rollback) { $Options += '--rollback' }
& $PythonPath -B $Core @Options
if ($LASTEXITCODE -ne 0) { throw 'Basalt update did not complete. See details above.' }
