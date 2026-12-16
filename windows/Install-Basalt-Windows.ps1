param(
    [string]$InstallDir = (Split-Path -Parent $PSScriptRoot),
    [string]$CondaEnvName = "basalt",
    [int]$Port = 8080,
    [string]$ApiKey,
    [switch]$OpenFirewall,
    [switch]$CheckOnly,
    [switch]$ModelOnly,
    [switch]$SkipModelDownload,
    [switch]$SkipCondaInit,
    [switch]$SkipStrataIntegration
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

if ($ModelOnly -and $SkipModelDownload) { throw "Khong ket hop -ModelOnly va -SkipModelDownload." }

function Get-BasaltSha256([string]$Path) {
    $Hasher = [Security.Cryptography.SHA256]::Create()
    try {
        $Stream = [IO.File]::OpenRead($Path)
        try { return [BitConverter]::ToString($Hasher.ComputeHash($Stream)).Replace('-', '') }
        finally { $Stream.Dispose() }
    } finally { $Hasher.Dispose() }
}

function Receive-SetupFile([string]$Url, [string]$File) {
    # Windows PowerShell 5.1 progress rendering slows down large binary downloads.
    $ProgressPreference = 'SilentlyContinue'
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            Invoke-WebRequest -Uri $Url -OutFile $File -UseBasicParsing -ErrorAction Stop
            return
        } catch {
            if ($attempt -eq 3) { throw }
            Write-Warning "Tai bi gian doan. Thu lai lan $($attempt+1)/3..."
            Start-Sleep -Seconds (2 * $attempt)
        }
    }
}

function Receive-BasaltModel {
    param([string]$Directory, [string]$Name, [string]$Url, [long]$Size, [string]$Sha256)
    New-Item -ItemType Directory -Force -Path $Directory | Out-Null
    $Target = Join-Path $Directory $Name
    $Part = "$Target.part"
    $LockPath = Join-Path $Directory '.download.lock'
    $Lock = [IO.File]::Open($LockPath, 'OpenOrCreate', 'ReadWrite', 'None')
    try {
        $Existing = Get-ChildItem -LiteralPath $Directory -Filter '*.basalt' -File |
            Where-Object Length -gt 0 | Select-Object -First 1
        if ($Existing) {
            Write-Host "Da co model, bo qua tai: $($Existing.FullName)"
            return
        }
        $Have = if (Test-Path -LiteralPath $Part) { (Get-Item -LiteralPath $Part).Length } else { 0L }
        $Drive = (Get-Item -LiteralPath $Directory).PSDrive
        if ($null -ne $Drive.Free -and $Drive.Free -lt ($Size - $Have)) {
            throw "Thieu dung luong o $Directory. Can tai them $($Size - $Have) byte."
        }
        # Native curl failures are handled by the resume loop, including on PowerShell 7.
        $PSNativeCommandUseErrorActionPreference = $false
        for ($Attempt = 1; $Attempt -le 5 -and $Have -lt $Size; $Attempt++) {
            Write-Host "Tai $Name tu byte $Have/$Size (lan $Attempt/5)"
            # Each retry obtains a fresh signed redirect and resumes from the on-disk length.
            & curl.exe -q --fail --location --proto '=https' --connect-timeout 30 --speed-limit 1024 --speed-time 120 --continue-at - --output $Part $Url
            if (Test-Path -LiteralPath $Part) { $Have = (Get-Item -LiteralPath $Part).Length }
            if ($Have -lt $Size -and $Attempt -lt 5) { Start-Sleep -Seconds (3 * $Attempt) }
        }
        if ($Have -lt $Size) { throw "Tai chua xong. Chay lai bo cai de tiep tuc tai." }
        Write-Host "Kiem tra SHA-256 cua $Name..."
        if ($Have -ne $Size -or (Get-BasaltSha256 $Part) -ne $Sha256) {
            Move-Item -LiteralPath $Part -Destination "$Part.bad.$([guid]::NewGuid())"
            throw "Sai kich thuoc hoac SHA-256. Da tach file loi. Chay lai bo cai de tai moi."
        }
        if ((Test-Path -LiteralPath $Target -PathType Leaf) -and (Get-Item -LiteralPath $Target).Length -eq 0) {
            [IO.File]::Replace($Part, $Target, "$Part.empty.$([guid]::NewGuid())")
        } else {
            [IO.File]::Move($Part, $Target)
        }
        Write-Host "Da xac minh va luu $Target"
    } finally {
        $Lock.Dispose()
    }
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   BASALT + QWEN4-35B-A3B ONE-CLICK INSTALLER (WINDOWS)   " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Kiem tra va cai cac thanh phan con thieu
function Get-BasaltInstallKey([string]$Directory) {
    foreach ($name in 'Start-Qwen4.bat','run_qwen.bat') {
        $path = Join-Path $Directory $name
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) { continue }
        $saved = $null
        # Read the literal setting without executing an existing launcher.
        foreach ($line in [IO.File]::ReadAllLines($path)) {
            if ($line -match '^\s*set\s+"MY_API_KEY=([^"]*)"\s*$') {
                $saved = $Matches[1]
                if ($saved -and $saved -ne 'CHANGE-ME-BEFORE-LAN-USE') { return $saved }
                break
            }
        }
        if ($null -eq $saved) {
            throw "Khong doc duoc API key tu $path. Hay chay bo cai PowerShell voi -ApiKey."
        }
        break
    }
    return [guid]::NewGuid().ToString('N')
}

function Test-VCRuntimeX64 {
    $hive = [Microsoft.Win32.RegistryKey]::OpenBaseKey('LocalMachine', 'Registry64')
    try {
        $key = $hive.OpenSubKey('SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64')
        if (!$key) { return $false }
        try { return ($key.GetValue('Installed', 0) -eq 1) }
        finally { $key.Dispose() }
    } finally { $hive.Dispose() }
}

function Install-BasaltPrerequisite([ValidateSet('VCRedist','Miniconda')]$Name) {
    if ($Name -eq 'VCRedist') {
        $url = 'https://aka.ms/vc14/vc_redist.x64.exe'
        $publisher = 'Microsoft Corporation'
        $arguments = '/install /quiet /norestart'
    } else {
        $url = 'https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe'
        $publisher = 'Anaconda, Inc.'
        $target = Join-Path $env:USERPROFILE 'miniconda3'
        if (Test-Path -LiteralPath $target) {
            throw "Da co $target nhung khong tim thay conda.exe. Kiem tra thu muc hoac dat CONDA_EXE."
        }
        # NSIS requires /D to be the final argument, without quotes.
        $arguments = "/InstallationType=JustMe /RegisterPython=0 /AddToPath=0 /S /D=$target"
    }
    $file = Join-Path ([IO.Path]::GetTempPath()) ("basalt-$Name-" + [guid]::NewGuid() + '.exe')
    try {
        Write-Host "Dang tai $Name tu $url"
        Receive-SetupFile $url $file
        $signature = Get-AuthenticodeSignature -LiteralPath $file
        if ($signature.Status -ne 'Valid' -or
            $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne $publisher) {
            throw "Chu ky so $Name khong hop le hoac sai nha phat hanh. Da dung cai dat."
        }
        Write-Host "Dang cai $Name..."
        $process = Start-Process -FilePath $file -ArgumentList $arguments -Wait -PassThru -WindowStyle Hidden
        if ($process.ExitCode -in 3010,1641) {
            throw "Can khoi dong lai Windows sau khi cai $Name. Sau do chay lai script."
        }
        if ($process.ExitCode -ne 0) { throw "Cai $Name that bai (ma $($process.ExitCode))." }
    } finally {
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -Force }
    }
}

function Initialize-BasaltPrerequisites([switch]$Preview) {
    $helper = Join-Path $PSScriptRoot 'Find-Conda.ps1'
    $vc = Test-VCRuntimeX64
    $found = & $helper -Optional
    if ($vc) { Write-Host 'Visual C++ x64: da cai' }
    else { Write-Host 'Visual C++ x64: se cai tu Microsoft' }
    if ($found) { Write-Host "Conda: $found" }
    else { Write-Host 'Miniconda: se cai tu Anaconda' }
    if ($Preview) { return }
    if (!$vc) {
        Install-BasaltPrerequisite VCRedist
        if (!(Test-VCRuntimeX64)) { throw 'Khong tim thay Visual C++ x64 sau khi cai.' }
    }
    if (!$found) {
        Install-BasaltPrerequisite Miniconda
        if (!(& $helper -Optional)) { throw 'Khong tim thay Conda sau khi cai Miniconda.' }
    }
}

$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)
Write-Host "Thu muc cai dat: $InstallDir"
$BinDir   = Join-Path $InstallDir "bin"
$ModelDir = Join-Path $InstallDir "models"


# 2. Kiem tra dieu kien phan cung (Pre-flight Checks)
Write-Host "`n[1/7] Kiem tra phan cung GPU, RAM va o dia..." -ForegroundColor Yellow

$NvidiaSmi = Get-Command "nvidia-smi.exe" -ErrorAction SilentlyContinue
if (-not $NvidiaSmi) {
    Write-Error "Khong tim thay nvidia-smi! Vui long cai dat NVIDIA Driver (>= 580) truoc."
}

$GpuInfoRaw = & nvidia-smi --query-gpu=name,memory.total,compute_cap,driver_version --format=csv,noheader,nounits | Select-Object -First 1
$GpuParts   = $GpuInfoRaw -split ","
if ($GpuParts.Count -ne 4) { throw "Khong doc duoc GPU tu nvidia-smi." }
$GpuName    = $GpuParts[0].Trim()
$VramMB     = [int]($GpuParts[1].Trim())
$ComputeCap = $GpuParts[2].Trim()

$OsInfo     = Get-CimInstance Win32_OperatingSystem
$TotalRamGB = [math]::Round($OsInfo.TotalVisibleMemorySize / 1MB, 1)

$DriveRoot  = [System.IO.Path]::GetPathRoot($InstallDir)
$DriveInfo  = Get-PSDrive -Name $DriveRoot.TrimEnd(":\") -ErrorAction SilentlyContinue
$FreeDiskGB = if ($DriveInfo) { [math]::Round($DriveInfo.Free / 1GB, 1) } else { 999 }

Write-Host "  - GPU phat hien : $GpuName ($VramMB MB VRAM | Compute $ComputeCap)" -ForegroundColor Green
Write-Host "  - RAM he thong  : $TotalRamGB GB" -ForegroundColor Green
Write-Host "  - O dia trong   : $FreeDiskGB GB tai $DriveRoot" -ForegroundColor Green

if (!$SkipModelDownload -and !$ModelOnly -and $FreeDiskGB -lt 38) {
    Write-Warning "O dia $DriveRoot con trong duoi 38 GB. Hay dam bao ban da tai san file .basalt hoac don them cho trong!"
}

if ([int]($GpuParts[3].Trim().Split('.')[0]) -lt 580) { throw "CUDA 13 can driver NVIDIA R580 tro len." }
if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
    throw "Bo cai nay danh cho Windows x64."
}
switch ($ComputeCap) {
    '8.6' {
        $Repo = 'dunkman/Basalt-Ampere'
        $Tag = 'v0.7.2-ampere.1'
        $Digest = '7b952d7e88fda81b3a2cc8fd3b6a21adf3052f5d067d8b1f0d11f66cadf914c6'
        $Pack = 'Qwen4-35B-A3B-Heretic-Q4_K_S-MTP.basalt'
    }
    '8.9' {
        $Repo = 'KurrynDev13/Basalt-Ada'
        $Tag = 'v0.7.3-ada.5'
        $Digest = '755ec303807319dba768863d7afa5fb5ff1f69cb89af4b3f0fda5a0156ec43ff'
        $Pack = 'Qwen4-35B-A3B-NVFP4.basalt'
    }
    '12.0' {
        $Repo = 'jesdga95/basalt'
        $Tag = 'v0.7.3'
        $Digest = '7da2e73c36262bec8d7d320eea5ac13eb8257989ff031332bd4975535ab11fbb'
        $Pack = 'Qwen4-35B-A3B-NVFP4.basalt'
    }
    default { throw "Chua co binary Windows cho compute capability $ComputeCap." }
}
$PleIoMode = if ($TotalRamGB -ge 46) { "ram" } else { "direct" }
$MaxContext = if ($VramMB -ge 22000) { 204800 } elseif ($VramMB -ge 15000) { 65536 } elseif ($VramMB -ge 11000 -or ($ComputeCap -eq '12.0' -and $VramMB -ge 7500)) { 32768 } elseif ($VramMB -ge 7500) { 16384 } else { 8192 }
if ($VramMB -lt 7500) { Write-Warning "VRAM duoi 8 GB co the khong du de nap model." }
$ProfileTag = "$GpuName / $MaxContext tokens"
$ReleaseUrl = "https://github.com/$Repo/releases/download/$Tag/basalt-$Tag-windows-x64.zip"
$Marker = Join-Path $InstallDir '.basalt-compute'
if ((Test-Path -LiteralPath $Marker) -and (Get-Content -LiteralPath $Marker -Raw).Trim() -ne $ComputeCap) {
    throw "Thu muc chua ban Basalt cho kien truc khac. Chon -InstallDir moi."
}
Write-Host "$Repo $Tag | $ProfileTag | --ple-io $PleIoMode | $Pack"
if ($ComputeCap -eq '8.6') {
    $ModelRepo = 'ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere'
    $Revision = '36182ea3e7a3e476d45e1a16188d1d33597fc6a0'
    $ModelSize = 37683454606L
    $ModelHash = '63d194d58915ae737c40990048a0cb744afe2abcacd08884dec657e34b39afad'
} else {
    $ModelRepo = 'jesdga/Qwen4-35B-A3B-Basalt'
    $Revision = 'fde27ca96fb02865c677d689a453ae23e826ddfb'
    $ModelSize = 34384266513L
    $ModelHash = '09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0'
}
$ModelUrl = "https://huggingface.co/$ModelRepo/resolve/$Revision/$Pack"
if (!$ModelOnly) { Initialize-BasaltPrerequisites -Preview:$CheckOnly }
if ($CheckOnly) { return }
if ($ModelOnly) {
    Receive-BasaltModel $ModelDir $Pack $ModelUrl $ModelSize $ModelHash
    return
}
if (!$ApiKey) { $ApiKey = Get-BasaltInstallKey $InstallDir }
New-Item -ItemType Directory -Force -Path $BinDir, $ModelDir | Out-Null

# 3. Kiem tra Conda & tao moi truong Python 3.12
Write-Host "`n[2/7] Thiet lap moi truong Conda Python 3.12 ('$CondaEnvName')..." -ForegroundColor Yellow
$CondaHelper = Join-Path $PSScriptRoot 'Find-Conda.ps1'
$CondaCmd = & $CondaHelper
Write-Host "Conda: $CondaCmd"

function Invoke-CondaChecked {
    & $CondaCmd @args
    if ($LASTEXITCODE -ne 0) { throw "Conda that bai ($LASTEXITCODE)." }
}
if (!$SkipCondaInit) {
    # On Windows the default shells are CMD and PowerShell.
    try {
        Invoke-CondaChecked init --user
    } catch {
        Write-Warning 'Khong the khoi tao shell. Basalt se dung truc tiep Conda da tim thay.'
    }
}
$EnvList = (Invoke-CondaChecked env list --json | Out-String | ConvertFrom-Json).envs
if (-not ($EnvList | Where-Object { (Split-Path $_ -Leaf) -eq $CondaEnvName })) {
    Write-Host "Tao moi truong $CondaEnvName voi Python 3.12 va pip tu conda-forge..."
    Invoke-CondaChecked create -n $CondaEnvName --override-channels --channel conda-forge python=3.12 pip -y
}
$Python = (Invoke-CondaChecked run -n $CondaEnvName python -c "import sys; print(sys.executable)" | Out-String).Trim()
function Invoke-EnvPython {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Python that bai ($LASTEXITCODE)." }
}
Invoke-EnvPython -c "import sys; sys.exit(sys.version_info[:2] < (3,12))"

Write-Host "[3/7] Kiem tra Basalt Windows x64..."
$BasaltExe = Join-Path $BinDir 'basalt.exe'
$Server = Join-Path $InstallDir 'serve\server.py'
if (!(Test-Path -LiteralPath $BasaltExe) -or !(Test-Path -LiteralPath $Server)) {
    $TempDir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
    try {
        $Zip = Join-Path $TempDir.FullName 'basalt.zip'
        Receive-SetupFile $ReleaseUrl $Zip
        if ((Get-BasaltSha256 $Zip) -ne $Digest) { throw "ZIP sai SHA-256." }
        Expand-Archive -LiteralPath $Zip -DestinationPath $TempDir.FullName -Force
        $Root = Join-Path $TempDir.FullName "basalt-$Tag-windows-x64"
        foreach ($Required in 'bin\basalt.exe','serve\server.py') {
            if (!(Test-Path (Join-Path $Root $Required))) { throw "Thieu $Required trong ZIP." }
        }
        foreach ($Item in 'bin','serve','tools','data','lib','requirements.txt','pyproject.toml','uv.lock','LICENSE','THIRD_PARTY_LICENSES') {
            $Source = Join-Path $Root $Item
            if (Test-Path -LiteralPath $Source) { Copy-Item -LiteralPath $Source -Destination $InstallDir -Recurse -Force }
        }
        Set-Content -LiteralPath $Marker -Value $ComputeCap -Encoding ascii
    } finally {
        if ($TempDir.Parent.FullName -eq [IO.Path]::GetTempPath().TrimEnd('\') -and ($TempDir.Name -as [guid])) {
            Remove-Item -LiteralPath $TempDir.FullName -Recurse -Force
        }
    }
} elseif (!(Test-Path -LiteralPath $Marker)) {
    Write-Warning "Giu binary co san. Hay kiem tra ban nay phu hop voi $Repo hoac dung thu muc moi."
}

Write-Host "[4/7] Cai phu thuoc Python va CUDA 13..."
$Requirements = Join-Path $InstallDir 'requirements.txt'
if (Test-Path -LiteralPath $Requirements) {
    Invoke-EnvPython -m pip --disable-pip-version-check --no-input install -r $Requirements
} else {
    # Basalt-Ada publishes these pins in pyproject.toml.
    Invoke-EnvPython -m pip --disable-pip-version-check --no-input install numpy==2.5.3 jinja2==3.1.6 markupsafe==3.0.3 regex==2026.9.10 pyyaml==6.0.3 tqdm==4.70.1 pillow==12.3.0 pypdf==7.0.1 psutil==7.2.2
}
Invoke-EnvPython -m pip --disable-pip-version-check --no-input install 'nvidia-cuda-runtime>=13,<14' 'nvidia-cublas>=13,<14'
$PySite = (Invoke-EnvPython -c "import sysconfig; print(sysconfig.get_path('purelib'))" | Out-String).Trim()
$Dlls = Get-ChildItem -LiteralPath (Join-Path $PySite 'nvidia') -Filter '*.dll' -Recurse
foreach ($Name in 'cudart64_13.dll','cublas64_13.dll','cublasLt64_13.dll') {
    $Dll = $Dlls | Where-Object Name -eq $Name | Select-Object -First 1
    if (!$Dll) { throw "Thieu CUDA DLL: $Name" }
    $Dest = Join-Path $BinDir $Name
    if (!(Test-Path -LiteralPath $Dest) -or (Get-BasaltSha256 $Dest) -ne (Get-BasaltSha256 $Dll.FullName)) {
        Copy-Item -LiteralPath $Dll.FullName -Destination $Dest -Force
    }
}

# 6. Sinh file Start-Qwen4.bat theo dung cau hinh may & mo Firewall (tuy chon)
Write-Host "`n[5/7] Tao script khoi chay nhanh Start-Qwen4.bat..." -ForegroundColor Yellow
$StartBatPath = Join-Path $InstallDir "Start-Qwen4.bat"
$HelperDest = Join-Path $InstallDir 'Find-Conda.ps1'
if ($CondaHelper -ne $HelperDest) {
    Copy-Item -LiteralPath $CondaHelper -Destination $HelperDest -Force
}
$BatContent = @"
@echo off
setlocal DisableDelayedExpansion
title Basalt Qwen4 Server ($ProfileTag - LAN)
set BASALT_PLE_CACHED=1

set "BASALT_ROOT=%~dp0"
if "%BASALT_ROOT:~-1%"=="\" set "BASALT_ROOT=%BASALT_ROOT:~0,-1%"

set "BASALT_CONDA_ENV=$CondaEnvName"
set "BASALT_PYTHON="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Find-Conda.ps1" -EnvName "%BASALT_CONDA_ENV%"') do set "BASALT_PYTHON=%%P"
if not defined BASALT_PYTHON exit /b 1
if not exist "%BASALT_PYTHON%" exit /b 1

set "MY_API_KEY=$ApiKey"
set "PORT=$Port"
set "MAX_CONTEXT=$MaxContext"
set "PLE_IO=$PleIoMode"

cd /d "%BASALT_ROOT%" || exit /b 1
set "UPDATE_CORE=%BASALT_ROOT%\basalt_update.py"
if exist "%UPDATE_CORE%" (
    "%BASALT_PYTHON%" -B "%UPDATE_CORE%" --install-dir "%BASALT_ROOT%" --startup
    if errorlevel 1 (
        echo [LOI] Cap nhat that bai. Kiem tra thong bao truoc khi khoi dong lai.
        pause
        exit /b 1
    )
)
cd /d "%BASALT_ROOT%\bin"

set "MODEL_FILE="
for %%M in ("%BASALT_ROOT%\models\*.basalt") do (
    if not defined MODEL_FILE if not "%%~zM"=="0" set "MODEL_FILE=%%~fM"
)

if not defined MODEL_FILE (
    echo [LOI] Khong tim thay file .basalt trong "%BASALT_ROOT%\models"!
    echo Vui long copy file model .basalt vao thu muc models roi chay lai.
    pause
    exit /b 1
)

echo Basalt EXE  : "%BASALT_ROOT%\bin\basalt.exe"
echo Model File  : "%MODEL_FILE%"
echo Max Context : %MAX_CONTEXT% tokens
echo PLE I/O     : %PLE_IO% (BASALT_PLE_CACHED=1)
echo LAN Access  : http://0.0.0.0:%PORT% (API Key enabled)
echo.

"%BASALT_ROOT%\bin\basalt.exe" serve "%MODEL_FILE%" --python "%BASALT_PYTHON%" ^
  --host 0.0.0.0 ^
  --port %PORT% ^
  --api-key "%MY_API_KEY%" ^
  --vision dynamic ^
  --kv k8v4 ^
  --max-context %MAX_CONTEXT% ^
  --ple-io %PLE_IO%

pause
"@
[System.IO.File]::WriteAllText($StartBatPath, ($BatContent -replace "`r?`n", "`r`n"), (New-Object System.Text.UTF8Encoding($false)))

# Copy ask.bat sang InstallDir neu dang chay tu thu muc repo
$CurrentScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AskSource = Join-Path $CurrentScriptDir "ask.bat"
if ((Test-Path -LiteralPath $AskSource) -and ($CurrentScriptDir.TrimEnd('\') -ne $InstallDir.TrimEnd('\'))) {
    Copy-Item -LiteralPath $AskSource -Destination (Join-Path $InstallDir "ask.bat") -Force
}

# Optional sharing files. Do not start a tunnel during setup.
foreach ($name in 'internet_gateway.py','control_panel.html','Export-URL.bat','Stop-Export.bat') {
    $src = Join-Path $PSScriptRoot "..\$name"
    $dst = Join-Path $InstallDir $name
    if ((Test-Path -LiteralPath $src) -and [IO.Path]::GetFullPath($src) -ne [IO.Path]::GetFullPath($dst)) {
        Copy-Item -LiteralPath $src -Destination $dst -Force
    }
}

# Include the updater when installing from a complete checkout.
$UpdateCore = Join-Path $PSScriptRoot '..\basalt_update.py'
$UpdateScript = Join-Path $PSScriptRoot 'Update-Basalt-Windows.ps1'
if ((Test-Path -LiteralPath $UpdateCore) -and (Test-Path -LiteralPath $UpdateScript)) {
    foreach ($Source in $UpdateCore,$UpdateScript) {
        $Destination = Join-Path $InstallDir (Split-Path $Source -Leaf)
        if ([IO.Path]::GetFullPath($Source) -ne [IO.Path]::GetFullPath($Destination)) {
            Copy-Item -LiteralPath $Source -Destination $Destination -Force
        }
    }
}

Write-Host "[6/7] Kiem tra model Qwen4..."
if (!$SkipModelDownload) {
    Receive-BasaltModel $ModelDir $Pack $ModelUrl $ModelSize $ModelHash
}
Write-Host "[7/7] Strata Auto Sync Context"
if ($SkipStrataIntegration) {
    Write-Host "Bo qua tich hop Strata. Giu nguyen cac loi tat hien co."
} else {
    try {
        foreach ($File in 'Start-Strata.ps1','Install-StrataLauncher.ps1') {
            $Source = Join-Path $PSScriptRoot $File
            $Destination = Join-Path $InstallDir $File
            if (!(Test-Path -LiteralPath $Source -PathType Leaf)) { throw "Thieu $Source" }
            if ([IO.Path]::GetFullPath($Source) -ne [IO.Path]::GetFullPath($Destination)) {
                Copy-Item -LiteralPath $Source -Destination $Destination -Force
            }
        }
        & (Join-Path $PSScriptRoot 'Install-StrataLauncher.ps1') -IfInstalled
    } catch {
        Write-Warning "Khong the tich hop Strata. Basalt van dung duoc. Chay lai Install-StrataLauncher.ps1. $($_.Exception.Message)"
    }
}

if ($OpenFirewall) {
    New-NetFirewallRule -DisplayName "Basalt LLM Server ($Port)" -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null
    Write-Host "  - Da mo cong $Port tren Windows Firewall cho mang LAN." -ForegroundColor Green
}

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host " HOAN TAT CAI DAT TAI: $InstallDir" -ForegroundColor Green
if ($SkipModelDownload) { Write-Host "Da bo qua tai. Dat model vao $ModelDir truoc khi chay." }
Write-Host " 1. Click dup '$StartBatPath' de chay Server" -ForegroundColor White
Write-Host " 2. Test tu CLI: .\ask.bat `"xin chao`"" -ForegroundColor White
Write-Host "==========================================================" -ForegroundColor Green
