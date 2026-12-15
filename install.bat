@echo off
setlocal DisableDelayedExpansion
title Basalt - Windows Setup
pushd "%~dp0" || goto missing
if not exist "windows\Install-Basalt-Windows.ps1" goto missing
if not exist "windows\Find-Conda.ps1" goto missing

echo Dang khoi dong bo cai Basalt...
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File ".\windows\Install-Basalt-Windows.ps1" %*
set "RESULT=%ERRORLEVEL%"
popd
if "%RESULT%"=="0" exit /b 0
echo [LOI] Cai dat chua hoan tat. Xem thong bao phia tren. Ma loi: %RESULT%
pause
exit /b %RESULT%

:missing
echo [LOI] Khong tim thay bo cai. Hay giai nen toan bo repo truoc khi chay install.bat.
pause
exit /b 1
