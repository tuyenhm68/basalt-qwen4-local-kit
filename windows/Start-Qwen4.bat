@echo off
title Basalt Qwen4 Server (RTX 3090 - 200K Context - LAN)
set BASALT_PLE_CACHED=1

REM Tự động nhận thư mục gốc (hoặc sửa cứng thành E:\basalt nếu đặt shortcut ở nơi khác)
set "BASALT_ROOT=%~dp0"
if "%BASALT_ROOT:~-1%"=="\" set "BASALT_ROOT=%BASALT_ROOT:~0,-1%"
if not exist "%BASALT_ROOT%\bin\basalt.exe" (
    if exist "E:\basalt\bin\basalt.exe" set "BASALT_ROOT=E:\basalt"
)

REM Cấu hình LAN API Key & Context
REM Lưu ý: Với RTX 3060 (12GB VRAM), hãy hạ MAX_CONTEXT xuống 32768
REM Với máy chỉ có 32GB RAM hệ thống, hãy đổi PLE_IO thành direct
set "MY_API_KEY=CHANGE-ME-BEFORE-LAN-USE"
set "PORT=8080"
set "MAX_CONTEXT=204800"
set "PLE_IO=ram"

call conda activate basalt

if not exist "%BASALT_ROOT%\bin\basalt.exe" (
    echo [LOI] Khong tim thay "%BASALT_ROOT%\bin\basalt.exe"!
    echo Hay chay Install-Basalt-Windows.ps1 hoac kiem tra lai duong dan thu muc bin.
    pause
    exit /b 1
)

cd /d "%BASALT_ROOT%\bin"

set "MODEL_FILE="
for %%M in ("%BASALT_ROOT%\models\*.basalt") do (
    if not defined MODEL_FILE set "MODEL_FILE=%%M"
)

if not defined MODEL_FILE (
    echo [LOI] Khong tim thay file .basalt trong "%BASALT_ROOT%\models"!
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
