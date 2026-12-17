@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "BASALT_CHECK_UPDATES=0"
if not "%~1"=="" if /i not "%~1"=="start" (
    echo Chay install.bat de cai dat, start.bat de khoi dong Basalt.
    popd
    exit /b 2
)
set "SERVER=kit\Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=run_qwen.bat"
if not exist "%SERVER%" (
    echo [LOI] Chua cai Basalt. Hay chay install.bat truoc.
    popd
    if "%~1"=="" pause
    exit /b 1
)
if not exist "kit\local_panel.py" goto direct
set "PANEL_PY="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$n='basalt'; if((Get-Content -LiteralPath $env:SERVER -Raw) -match '(?im)^set .BASALT_CONDA_ENV=([^\x22]+)'){$n=$Matches[1]}; foreach($h in '.\kit\Find-Conda.ps1','.\Find-Conda.ps1','.\windows\Find-Conda.ps1'){if(Test-Path -LiteralPath $h){ & $h -EnvName $n; break }}"') do set "PANEL_PY=%%P"
if not defined PANEL_PY goto direct
"%PANEL_PY%" -I -B kit\local_panel.py "%SERVER%"
goto done
:direct
echo [CANH BAO] Kiem tra kit\local_panel.py va Conda. Chay Basalt khong co Control Panel. 1>&2
call "%SERVER%"
:done
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
