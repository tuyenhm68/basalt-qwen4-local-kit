@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "ACTION=%~1"
set "MENU="
if defined ACTION goto dispatch
if not exist "kit\Start-Qwen4.bat" if not exist "Start-Qwen4.bat" if not exist "run_qwen.bat" goto install
set "MENU=1"
echo.
echo   Basalt Local Kit
echo   1. Start local server (Chay noi bo)
echo   2. Export URL + Control Panel (Chia se Internet)
echo   3. Sharing status (Trang thai chia se)
echo   4. Stop sharing (Dung chia se)
echo   5. Check API (Kiem tra API)
echo   6. Check for updates (Kiem tra ban moi)
echo   7. Update (Cap nhat)
if exist "windows\Install-Basalt-Windows.ps1" echo   8. Install / repair (Cai dat / sua loi)
echo   0. Exit (Thoat)
choice /c 123456780 /n /m "Select (Chon): "
if errorlevel 9 goto quit
if not errorlevel 1 goto quit
for /f "tokens=%errorlevel%" %%A in ("start export status stop check version update install") do set "ACTION=%%A"
:dispatch
if /i "%ACTION%"=="install" goto install
if /i "%ACTION%"=="start" goto start
if /i "%ACTION%"=="ask" goto ask
if /i "%ACTION%"=="version" goto update
if /i "%ACTION%"=="update" goto update
if /i "%ACTION%"=="rollback" goto update
if /i "%ACTION%"=="export" set "ACTION=localhost"
for %%A in (localhost status stop check clipboard-check) do if "%ACTION%"=="%%A" goto gateway
echo start.bat [install/start/export/status/stop/check/clipboard-check/version/update/rollback/ask "prompt"]
popd
exit /b 2

:install
if not exist "windows\Install-Basalt-Windows.ps1" goto missing
"%PS%" -NoProfile -ExecutionPolicy Bypass -File ".\windows\Install-Basalt-Windows.ps1" %2 %3 %4 %5 %6 %7 %8 %9
goto done
:start
set "SERVER=kit\Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=run_qwen.bat"
if not exist "%SERVER%" goto missing
set "MENU="
call "%SERVER%"
goto done
:ask
set "ASK=kit\ask.bat"
if not exist "%ASK%" set "ASK=ask.bat"
if not exist "%ASK%" goto missing
popd
"%~dp0%ASK%" %2 %3
:update
set "UPDATER=windows\Update-Basalt-Windows.ps1"
if not exist "%UPDATER%" set "UPDATER=kit\Update-Basalt-Windows.ps1"
if not exist "%UPDATER%" set "UPDATER=Update-Basalt-Windows.ps1"
set "FLAG="
if /i "%ACTION%"=="version" set "FLAG=-CheckOnly"
if /i "%ACTION%"=="rollback" set "FLAG=-Rollback"
"%PS%" -NoProfile -ExecutionPolicy Bypass -File "%UPDATER%" %FLAG%
goto done
:gateway
set "BASALT_PYTHON="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$n='basalt'; foreach($f in 'kit\Start-Qwen4.bat','Start-Qwen4.bat','run_qwen.bat'){if(Test-Path -LiteralPath $f){if([IO.File]::ReadAllText((Resolve-Path -LiteralPath $f).Path) -match '(?im)^set .BASALT_CONDA_ENV=([^\x22]+)'){ $n=$Matches[1] }; break }}; $h='.\kit\Find-Conda.ps1'; if(!(Test-Path -LiteralPath $h)){$h='.\Find-Conda.ps1'}; if(!(Test-Path -LiteralPath $h)){$h='.\windows\Find-Conda.ps1'}; & $h -EnvName $n"') do set "BASALT_PYTHON=%%P"
if not defined BASALT_PYTHON goto missing
"%BASALT_PYTHON%" -I -B kit\internet_gateway.py %ACTION%
:done
set "RESULT=%ERRORLEVEL%"
popd
if defined MENU (pause) else if not "%RESULT%"=="0" if "%~1"=="" pause
exit /b %RESULT%
:missing
echo [LOI] Chay start.bat install tu thu muc repo day du.
popd
if "%~1"=="" pause
exit /b 1
:quit
popd
exit /b 0
