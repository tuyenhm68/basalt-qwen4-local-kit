param(
    [string]$InstallDir = "E:\basalt",
    [string]$CondaEnvName = "basalt",
    [int]$Port = 8080,
    [string]$ApiKey = "CHANGE-ME-BEFORE-LAN-USE",
    [switch]$OpenFirewall,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   BASALT + QWEN4-35B-A3B ONE-CLICK INSTALLER (WINDOWS)   " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Tạo cấu trúc thư mục
$BinDir   = Join-Path $InstallDir "bin"
$ModelDir = Join-Path $InstallDir "models"


# 2. Kiểm tra điều kiện phần cứng (Pre-flight Checks)
Write-Host "`n[1/5] Kiểm tra phần cứng GPU, RAM và ổ đĩa..." -ForegroundColor Yellow

$NvidiaSmi = Get-Command "nvidia-smi.exe" -ErrorAction SilentlyContinue
if (-not $NvidiaSmi) {
    Write-Error "Không tìm thấy nvidia-smi! Vui lòng cài đặt NVIDIA Driver (>= 580) trước."
}

$GpuInfoRaw = & nvidia-smi --query-gpu=name,memory.total,compute_cap,driver_version --format=csv,noheader,nounits | Select-Object -First 1
$GpuParts   = $GpuInfoRaw -split ","
if ($GpuParts.Count -ne 4) { throw "Không đọc được GPU từ nvidia-smi." }
$GpuName    = $GpuParts[0].Trim()
$VramMB     = [int]($GpuParts[1].Trim())
$ComputeCap = $GpuParts[2].Trim()

$OsInfo     = Get-CimInstance Win32_OperatingSystem
$TotalRamGB = [math]::Round($OsInfo.TotalVisibleMemorySize / 1MB, 1)

$DriveRoot  = [System.IO.Path]::GetPathRoot($InstallDir)
$DriveInfo  = Get-PSDrive -Name $DriveRoot.TrimEnd(":\") -ErrorAction SilentlyContinue
$FreeDiskGB = if ($DriveInfo) { [math]::Round($DriveInfo.Free / 1GB, 1) } else { 999 }

Write-Host "  - GPU phát hiện : $GpuName ($VramMB MB VRAM | Compute $ComputeCap)" -ForegroundColor Green
Write-Host "  - RAM hệ thống  : $TotalRamGB GB" -ForegroundColor Green
Write-Host "  - Ổ đĩa trống   : $FreeDiskGB GB tại $DriveRoot" -ForegroundColor Green

if ($FreeDiskGB -lt 38) {
    Write-Warning "Ổ đĩa $DriveRoot còn trống dưới 38 GB. Hãy đảm bảo bạn đã tải sẵn file .basalt hoặc dọn thêm chỗ trống!"
}

if ([int]($GpuParts[3].Trim().Split('.')[0]) -lt 580) { throw "CUDA 13 cần driver NVIDIA R580 trở lên." }
if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
    throw "Bộ cài này dành cho Windows x64."
}
switch ($ComputeCap) {
    '8.6' {
        $Repo = 'dunkman/Basalt-Ampere'
        $Tag = 'v0.7.2-ampere.1'
        $Digest = '7b952d7e88fda81b3a2cc8fd3b6a21adf3052f5d067d8b1f0d11f66cadf914c6'
        $Pack = 'GGUF-converted .basalt (Q4_K_S / IQ3), không dùng NVFP4 hoặc hc_fp8'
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
    default { throw "Chưa có binary Windows cho compute capability $ComputeCap." }
}
$PleIoMode = if ($TotalRamGB -ge 46) { "ram" } else { "direct" }
$MaxContext = if ($VramMB -ge 22000) { 204800 } elseif ($VramMB -ge 15000) { 65536 } elseif ($VramMB -ge 11000 -or ($ComputeCap -eq '12.0' -and $VramMB -ge 7500)) { 32768 } elseif ($VramMB -ge 7500) { 16384 } else { 8192 }
if ($VramMB -lt 7500) { Write-Warning "VRAM dưới 8 GB có thể không đủ để nạp model." }
$ProfileTag = "$GpuName / $MaxContext tokens"
$ReleaseUrl = "https://github.com/$Repo/releases/download/$Tag/basalt-$Tag-windows-x64.zip"
$Marker = Join-Path $InstallDir '.basalt-compute'
if ((Test-Path $Marker) -and (Get-Content $Marker -Raw).Trim() -ne $ComputeCap) {
    throw "Thư mục chứa bản Basalt cho kiến trúc khác. Chọn -InstallDir mới."
}
Write-Host "$Repo $Tag | $ProfileTag | --ple-io $PleIoMode | $Pack"
if ($CheckOnly) { return }
New-Item -ItemType Directory -Force -Path $BinDir, $ModelDir | Out-Null

# 3. Kiểm tra Conda & tạo môi trường Python 3.12
Write-Host "`n[2/5] Thiết lập môi trường Conda Python 3.12 ('$CondaEnvName')..." -ForegroundColor Yellow
$CondaCmd = Get-Command "conda" -ErrorAction SilentlyContinue
if (-not $CondaCmd) {
    Write-Error "Không tìm thấy lệnh 'conda'. Hãy cài Miniconda3 (winget install -e --id Anaconda.Miniconda3) và chạy 'conda init powershell'."
}

function Invoke-CondaChecked {
    & conda @args
    if ($LASTEXITCODE -ne 0) { throw "Conda thất bại ($LASTEXITCODE)." }
}
$EnvList = (Invoke-CondaChecked env list --json | Out-String | ConvertFrom-Json).envs
if (-not ($EnvList | Where-Object { (Split-Path $_ -Leaf) -eq $CondaEnvName })) {
    Invoke-CondaChecked create -n $CondaEnvName python=3.12 -y
}
$Python = (Invoke-CondaChecked run -n $CondaEnvName python -c "import sys; print(sys.executable)" | Out-String).Trim()
function Invoke-EnvPython {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Python thất bại ($LASTEXITCODE)." }
}
Invoke-EnvPython -c "import sys; sys.exit(sys.version_info[:2] < (3,12))"

Write-Host "[3/5] Kiểm tra Basalt Windows x64..."
$BasaltExe = Join-Path $BinDir 'basalt.exe'
$Server = Join-Path $InstallDir 'serve\server.py'
if (!(Test-Path $BasaltExe) -or !(Test-Path $Server)) {
    $TempDir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
    try {
        $Zip = Join-Path $TempDir.FullName 'basalt.zip'
        Invoke-WebRequest -Uri $ReleaseUrl -OutFile $Zip -UseBasicParsing
        if ((Get-FileHash $Zip -Algorithm SHA256).Hash -ne $Digest) { throw "ZIP sai SHA-256." }
        Expand-Archive -LiteralPath $Zip -DestinationPath $TempDir.FullName -Force
        $Root = Join-Path $TempDir.FullName "basalt-$Tag-windows-x64"
        foreach ($Required in 'bin\basalt.exe','serve\server.py') {
            if (!(Test-Path (Join-Path $Root $Required))) { throw "Thiếu $Required trong ZIP." }
        }
        foreach ($Item in 'bin','serve','tools','data','lib','requirements.txt','pyproject.toml','uv.lock','LICENSE','THIRD_PARTY_LICENSES') {
            $Source = Join-Path $Root $Item
            if (Test-Path $Source) { Copy-Item -LiteralPath $Source -Destination $InstallDir -Recurse -Force }
        }
        Set-Content -LiteralPath $Marker -Value $ComputeCap -Encoding ascii
    } finally {
        if ($TempDir.Parent.FullName -eq [IO.Path]::GetTempPath().TrimEnd('\') -and ($TempDir.Name -as [guid])) {
            Remove-Item -LiteralPath $TempDir.FullName -Recurse -Force
        }
    }
} elseif (!(Test-Path $Marker)) {
    Write-Warning "Giữ binary có sẵn. Hãy kiểm tra bản này phù hợp với $Repo hoặc dùng thư mục mới."
}

Write-Host "[4/5] Cài phụ thuộc Python và CUDA 13..."
$Requirements = Join-Path $InstallDir 'requirements.txt'
if (Test-Path $Requirements) {
    Invoke-EnvPython -m pip install -r $Requirements
} else {
    # Basalt-Ada publishes these pins in pyproject.toml.
    Invoke-EnvPython -m pip install numpy==2.5.3 jinja2==3.1.6 markupsafe==3.0.3 regex==2026.9.10 pyyaml==6.0.3 tqdm==4.70.1 pillow==12.3.0 pypdf==7.0.1 psutil==7.2.2
}
Invoke-EnvPython -m pip install 'nvidia-cuda-runtime>=13,<14' 'nvidia-cublas>=13,<14'
$PySite = (Invoke-EnvPython -c "import sysconfig; print(sysconfig.get_path('purelib'))" | Out-String).Trim()
$Dlls = Get-ChildItem -Path (Join-Path $PySite 'nvidia') -Filter '*.dll' -Recurse
foreach ($Name in 'cudart64_13.dll','cublas64_13.dll','cublasLt64_13.dll') {
    $Dll = $Dlls | Where-Object Name -eq $Name | Select-Object -First 1
    if (!$Dll) { throw "Thiếu CUDA DLL: $Name" }
    $Dest = Join-Path $BinDir $Name
    if (!(Test-Path $Dest) -or (Get-FileHash $Dest).Hash -ne (Get-FileHash $Dll.FullName).Hash) {
        Copy-Item -LiteralPath $Dll.FullName -Destination $Dest -Force
    }
}

# 6. Sinh file Start-Qwen4.bat theo đúng cấu hình máy & mở Firewall (tùy chọn)
Write-Host "`n[5/5] Tạo script khởi chạy nhanh Start-Qwen4.bat..." -ForegroundColor Yellow
$StartBatPath = Join-Path $InstallDir "Start-Qwen4.bat"
$BatContent = @"
@echo off
title Basalt Qwen4 Server ($ProfileTag - LAN)
set BASALT_PLE_CACHED=1

set "BASALT_ROOT=%~dp0"
if "%BASALT_ROOT:~-1%"=="\" set "BASALT_ROOT=%BASALT_ROOT:~0,-1%"

set "MY_API_KEY=$ApiKey"
set "PORT=$Port"
set "MAX_CONTEXT=$MaxContext"
set "PLE_IO=$PleIoMode"

cd /d "%BASALT_ROOT%\bin"

set "MODEL_FILE="
for %%M in ("%BASALT_ROOT%\models\*.basalt") do (
    if not defined MODEL_FILE set "MODEL_FILE=%%M"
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

"%BASALT_ROOT%\bin\basalt.exe" serve "%MODEL_FILE%" --python "$Python" ^
  --host 0.0.0.0 ^
  --port %PORT% ^
  --api-key "%MY_API_KEY%" ^
  --kv k8v4 ^
  --max-context %MAX_CONTEXT% ^
  --ple-io %PLE_IO%

pause
"@
[System.IO.File]::WriteAllText($StartBatPath, ($BatContent -replace "`r?`n", "`r`n"), (New-Object System.Text.UTF8Encoding($false)))

# Copy ask.bat sang InstallDir nếu đang chạy từ thư mục repo
$CurrentScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AskSource = Join-Path $CurrentScriptDir "ask.bat"
if ((Test-Path $AskSource) -and ($CurrentScriptDir -ne $InstallDir)) {
    Copy-Item -Path $AskSource -Destination (Join-Path $InstallDir "ask.bat") -Force
}

if ($OpenFirewall) {
    New-NetFirewallRule -DisplayName "Basalt LLM Server ($Port)" -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null
    Write-Host "  - Đã mở cổng $Port trên Windows Firewall cho mạng LAN." -ForegroundColor Green
}

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host " HOÀN TẤT CÀI ĐẶT TẠI: $InstallDir" -ForegroundColor Green
Write-Host " 1. Đặt $Pack vào $ModelDir" -ForegroundColor White
Write-Host " 2. Click đúp '$StartBatPath' để chạy Server" -ForegroundColor White
Write-Host " 3. Test từ CLI: .\ask.bat `"xin chào`"" -ForegroundColor White
Write-Host "==========================================================" -ForegroundColor Green
