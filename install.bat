@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "windows\Install-Basalt-Windows.ps1" (
    echo [LOI] Thieu bo cai. Hay giai nen day du repo.
    popd
    pause
    exit /b 1
)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "windows\Install-Basalt-Windows.ps1" -SkipStrataIntegration %*
set "RESULT=%ERRORLEVEL%"
popd
if "%~1"=="" pause
exit /b %RESULT%
