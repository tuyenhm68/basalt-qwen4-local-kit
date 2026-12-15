param(
    [string]$InstallDir = "E:\basalt",
    [string]$CondaEnvName = "basalt",
    [int]$Port = 8080,
    [string]$ApiKey = "CHANGE-ME-BEFORE-LAN-USE",
    [switch]$OpenFirewall
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   BASALT + QWEN4-35B-A3B ONE-CLICK INSTALLER (WINDOWS)   " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Tạo cấu trúc thư mục
$BinDir   = Join-Path $InstallDir "bin"
$ModelDir = Join-Path $InstallDir "models"
New-Item -ItemType Directory -Force -Path $BinDir, $ModelDir | Out-Null

# 2. Kiểm tra điều kiện phần cứng (Pre-flight Checks)
Write-Host "`n[1/5] Kiểm tra phần cứng GPU, RAM và ổ đĩa..." -ForegroundColor Yellow

$NvidiaSmi = Get-Command "nvidia-smi.exe" -ErrorAction SilentlyContinue
if (-not $NvidiaSmi) {
    Write-Error "Không tìm thấy nvidia-smi! Vui lòng cài đặt NVIDIA Driver (>= 570.x) trước."
}

$GpuInfoRaw = & nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader,nounits | Select-Object -First 1
$GpuParts   = $GpuInfoRaw -split ","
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

# Tự động chọn Profile tối ưu theo VRAM và RAM
$PleIoMode = if ($TotalRamGB -ge 46) { "ram" } else { "direct" }
if ($VramMB -ge 22000) {
    # Profile RTX 3090 (24GB)
    $MaxContext = 204800
    $ProfileTag = "RTX 3090 / 24GB+ Profile (200K Context)"
} elseif ($VramMB -ge 11000) {
    # Profile RTX 3060 (12GB)
    $MaxContext = 32768
    $ProfileTag = "RTX 3060 / 12GB Profile (32K Context, 3-Tier VRAM+RAM)"
} else {
    # Profile 8GB VRAM
    $MaxContext = 16384
    $ProfileTag = "8GB VRAM Profile (16K Context)"
}
Write-Host "  - Cấu hình chọn : $ProfileTag | --ple-io $PleIoMode" -ForegroundColor Cyan

# 3. Kiểm tra Conda & tạo môi trường Python 3.12
Write-Host "`n[2/5] Thiết lập môi trường Conda Python 3.12 ('$CondaEnvName')..." -ForegroundColor Yellow
$CondaCmd = Get-Command "conda" -ErrorAction SilentlyContinue
if (-not $CondaCmd) {
    Write-Error "Không tìm thấy lệnh 'conda'. Hãy cài Miniconda3 (winget install -e --id Anaconda.Miniconda3) và chạy 'conda init powershell'."
}

$EnvList = & conda env list
if ($EnvList -notmatch "\b$CondaEnvName\b") {
    & conda create -n $CondaEnvName python=3.12 -y
} else {
    Write-Host "  - Môi trường Conda '$CondaEnvName' đã tồn tại." -ForegroundColor Green
}

# 4. Cài thư viện Python & trích xuất DLL CUDA 13 vào thư mục bin
Write-Host "`n[3/5] Cài đặt thư viện Python & nạp CUDA 13 Runtime DLLs..." -ForegroundColor Yellow
& conda run -n $CondaEnvName pip install --upgrade pip
& conda run -n $CondaEnvName pip install regex tokenizers jinja2 pillow numpy safetensors tiktoken pyyaml requests huggingface_hub nvidia-cuda-runtime-cu13 nvidia-cublas-cu13

# Tìm đường dẫn site-packages của môi trường basalt để copy DLL CUDA 13 sang bin
$PySite = (& conda run -n $CondaEnvName python -c "import site; print(site.getsitepackages()[-1])").Trim()
$NvidiaPkgDir = Join-Path $PySite "nvidia"
if (Test-Path $NvidiaPkgDir) {
    $CudaDlls = Get-ChildItem -Path $NvidiaPkgDir -Filter "*13*.dll" -Recurse
    foreach ($Dll in $CudaDlls) {
        Copy-Item -Path $Dll.FullName -Destination (Join-Path $BinDir $Dll.Name) -Force
        Write-Host "  - Đã nạp DLL: $($Dll.Name) -> $BinDir" -ForegroundColor Green
    }
}

# 5. Kiểm tra hoặc tải Basalt Binary
Write-Host "`n[4/5] Kiểm tra bộ thực thi Basalt..." -ForegroundColor Yellow
$BasaltExe = Join-Path $BinDir "basalt.exe"
if (-not (Test-Path $BasaltExe)) {
    if ($ComputeCap -eq "8.6") {
        $ReleaseUrl = "https://github.com/dunkman/Basalt-Ampere/releases/download/v0.7.2-ampere.1/basalt-v0.7.2-ampere.1-windows-x64-sm86.zip"
        $ZipTmp = Join-Path $InstallDir "basalt-ampere-win.zip"
        Write-Host "  - Đang tải Basalt-Ampere (sm_86) cho RTX 30-series..." -ForegroundColor Cyan
        try {
            Invoke-WebRequest -Uri $ReleaseUrl -OutFile $ZipTmp -UseBasicParsing
            Expand-Archive -Path $ZipTmp -DestinationPath (Join-Path $InstallDir "_tmp_extract") -Force
            $FoundExe = Get-ChildItem -Path (Join-Path $InstallDir "_tmp_extract") -Filter "basalt.exe" -Recurse | Select-Object -First 1
            if ($FoundExe) {
                Copy-Item -Path (Join-Path $FoundExe.DirectoryName "*") -Destination $BinDir -Recurse -Force
                Write-Host "  - Đã giải nén basalt.exe vào $BinDir" -ForegroundColor Green
            }
            Remove-Item $ZipTmp -Force -ErrorAction SilentlyContinue
            Remove-Item (Join-Path $InstallDir "_tmp_extract") -Recurse -Force -ErrorAction SilentlyContinue
        } catch {
            Write-Warning "Không thể tải tự động từ GitHub Release. Hãy tải bản zip Windows sm_86 từ https://github.com/dunkman/Basalt-Ampere/releases và giải nén basalt.exe vào $BinDir"
        }
    } else {
        Write-Warning "Chưa có basalt.exe trong $BinDir. Vui lòng tải bản Basalt phù hợp kiến trúc Compute $ComputeCap và đặt basalt.exe vào $BinDir."
    }
} else {
    Write-Host "  - Đã có sẵn: $BasaltExe" -ForegroundColor Green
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

call conda activate $CondaEnvName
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

"%BASALT_ROOT%\bin\basalt.exe" serve "%MODEL_FILE%" ^
  --host 0.0.0.0 ^
  --port %PORT% ^
  --api-key "%MY_API_KEY%" ^
  --kv k8v4 ^
  --kv-resident 20480 ^
  --max-context %MAX_CONTEXT% ^
  --drafter dflash2 ^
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
Write-Host " 1. Đặt file model .basalt vào: $ModelDir" -ForegroundColor White
Write-Host " 2. Click đúp '$StartBatPath' để chạy Server" -ForegroundColor White
Write-Host " 3. Test từ CLI: .\ask.bat `"xin chào`"" -ForegroundColor White
Write-Host "==========================================================" -ForegroundColor Green
