# Print the Conda command, or resolve a named environment for a batch launcher.
param([string]$EnvName, [switch]$Optional)
$ErrorActionPreference = 'Stop'
function Find-CondaCommand {
    if ($env:CONDA_EXE -and (Test-Path -LiteralPath $env:CONDA_EXE -PathType Leaf)) {
        return $env:CONDA_EXE
    }
    $cmd = Get-Command conda.exe,conda.bat -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    foreach ($root in @($env:USERPROFILE, $env:LOCALAPPDATA, $env:ProgramData, $env:ProgramFiles)) {
        if (!$root) { continue }
        foreach ($name in 'miniconda3','anaconda3','miniforge3') {
            $exe = Join-Path $root "$name\Scripts\conda.exe"
            if (Test-Path -LiteralPath $exe -PathType Leaf) { return $exe }
        }
    }
    if ($Optional) { return }
    throw 'Khong tim thay Conda. Chay winget install -e --id Anaconda.Miniconda3 hoac dat CONDA_EXE tro den conda.exe.'
}
$conda = Find-CondaCommand
if (!$EnvName) { return $conda }
$python = (& $conda run -n $EnvName python -c "import sys; print(sys.executable)" | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or !$python -or !(Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Khong tim thay Python trong moi truong Conda '$EnvName'."
}
$python
