@echo off
setlocal DisableDelayedExpansion
title Basalt Qwen4 Server (Windows x64 - LAN)
set BASALT_PLE_CACHED=1

set "BASALT_ROOT=%~dp0"
if not exist "%BASALT_ROOT%bin\basalt.exe" if exist "%~dp0..\Start-Qwen4.bat" (
    "%~dp0..\Start-Qwen4.bat"
)
if not exist "%BASALT_ROOT%bin\basalt.exe" if exist "%~dp0..\kit\basalt_update.py" set "BASALT_ROOT=%~dp0.."
if "%BASALT_ROOT:~-1%"=="\" set "BASALT_ROOT=%BASALT_ROOT:~0,-1%"

REM Cau hinh LAN API Key & Context
REM Conservative defaults. Use the installer for GPU-specific settings.
set "MY_API_KEY=CHANGE-ME-BEFORE-LAN-USE"
set "PORT=8080"
set "MAX_CONTEXT=16384"
set "PLE_IO=direct"

set "BASALT_CONDA_ENV=basalt"
set "BASALT_PYTHON="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Find-Conda.ps1" -EnvName "%BASALT_CONDA_ENV%"') do set "BASALT_PYTHON=%%P"
if not defined BASALT_PYTHON exit /b 1

if not exist "%BASALT_ROOT%\bin\basalt.exe" (
    echo [LOI] Khong tim thay "%BASALT_ROOT%\bin\basalt.exe"!
    echo Hay chay Install-Basalt-Windows.ps1 hoac kiem tra lai duong dan thu muc bin.
    pause
    exit /b 1
)

cd /d "%BASALT_ROOT%" || exit /b 1
set "UPDATE_CORE=%BASALT_ROOT%\kit\basalt_update.py"
if exist "%~dp0..\kit\basalt_update.py" if exist "%~dp0Update-Basalt-Windows.ps1" set "UPDATE_CORE=%~dp0..\kit\basalt_update.py"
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
    pause
    exit /b 1
)

echo Basalt EXE  : "%BASALT_ROOT%\bin\basalt.exe"
echo Model File  : "%MODEL_FILE%"
echo Max Context : %MAX_CONTEXT% tokens
echo PLE I/O     : %PLE_IO% (BASALT_PLE_CACHED=1)
echo Direct API  : http://127.0.0.1:%PORT%/v1 - Admin API key
echo LAN API     : [server] network - Admin API key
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
