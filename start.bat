@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "BASALT_CHECK_UPDATES=0"
if /i "%~1"=="install" goto install
if not "%~1"=="" if /i not "%~1"=="start" (
    echo Dung start.bat de chay Basalt noi bo.
    popd
    exit /b 2
)
if exist "kit\Start-Qwen4.bat" goto launch
if exist "Start-Qwen4.bat" goto launch
if exist "run_qwen.bat" goto launch
:install
if not exist "windows\Install-Basalt-Windows.ps1" (
    echo [LOI] Thieu bo cai. Hay giai nen day du repo.
    popd
    pause
    exit /b 1
)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "windows\Install-Basalt-Windows.ps1" -SkipStrataIntegration %2 %3 %4 %5 %6 %7 %8 %9
if errorlevel 1 goto failed
if /i "%~1"=="install" goto done
:launch
set "SERVER=kit\Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=run_qwen.bat"
call "%SERVER%"
:done
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
:failed
set "RESULT=%ERRORLEVEL%"
popd
if "%~1"=="" pause
exit /b %RESULT%
