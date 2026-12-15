[CmdletBinding()]
param(
    [switch]$Restore,
    [switch]$IfInstalled,
    [string]$StrataExe
)
$ErrorActionPreference = 'Stop'
$folder = Join-Path $env:LOCALAPPDATA 'Basalt-Qwen4\StrataLauncher'
$scriptPath = Join-Path $folder 'Start-Strata.ps1'
$defaultExe = Join-Path $env:LOCALAPPDATA 'Programs\Strata\strata-desktop.exe'
if (!$Restore) {
    if (!$StrataExe) {
        $StrataExe = @($defaultExe, (Join-Path $env:ProgramFiles 'Strata\strata-desktop.exe')) |
            Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    }
    if (!$StrataExe -or !(Test-Path -LiteralPath $StrataExe -PathType Leaf)) {
        if ($IfInstalled) {
            Write-Host 'Chua tim thay Strata. Sau khi cai Strata, chay Install-StrataLauncher.ps1 trong thu muc Basalt.'
            return
        }
        throw 'Strata not found. Specify -StrataExe with the full path to strata-desktop.exe.'
    }
    $exe = (Get-Item -LiteralPath $StrataExe).FullName
}
$ps = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$arguments = '-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -File "' + $scriptPath + '"'
$baseArguments = $arguments
if (!$Restore -and $exe -ne $defaultExe) {
    $arguments += ' -StrataExe "' + $exe + '"'
}
$shell = New-Object -ComObject WScript.Shell
if (!$Restore) {
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Start-Strata.ps1') -Destination $scriptPath -Force
}
foreach ($location in 'Programs','DesktopDirectory') {
    $directory = [Environment]::GetFolderPath($location)
    if (!$directory) { Write-Warning "Missing folder: $location"; continue }
    $link = Join-Path $directory 'Strata.lnk'
    $backup = Join-Path $folder "$location.original.lnk"
    $created = Join-Path $folder "$location.created"
    $exists = Test-Path -LiteralPath $link
    $shortcut = $shell.CreateShortcut($link)
    $ours = $shortcut.TargetPath -eq $ps -and ($shortcut.Arguments -eq $baseArguments -or $shortcut.Arguments.StartsWith($baseArguments + ' -StrataExe "'))
    if ($Restore) {
        if (!$ours) { continue }
        if (Test-Path -LiteralPath $backup) {
            Copy-Item -LiteralPath $backup -Destination $link -Force
        } elseif (Test-Path -LiteralPath $created) {
            Remove-Item -LiteralPath $link
        }
        Write-Host "Restored $link"
        continue
    }
    if ($exists -and !$ours) {
        if ($shortcut.TargetPath -ne $exe -or $shortcut.Arguments) {
            Write-Warning "Keeping custom shortcut: $link"
            continue
        }
        if (!(Test-Path -LiteralPath $backup)) { Copy-Item -LiteralPath $link -Destination $backup }
    } elseif (!$exists) {
        New-Item -ItemType File -Path $created -Force | Out-Null
    }
    $shortcut.TargetPath = $ps
    $shortcut.Arguments = $arguments
    $shortcut.IconLocation = "$exe,0"
    $shortcut.Description = 'Strata - Basalt Auto Sync Context'
    $shortcut.WorkingDirectory = $folder
    $shortcut.WindowStyle = 7
    $shortcut.Save()
    Write-Host "Enabled $link"
}
