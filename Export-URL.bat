@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "BASALT_PYTHON="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$n='basalt'; foreach($f in 'Start-Qwen4.bat','run_qwen.bat'){if(Test-Path -LiteralPath $f){if([IO.File]::ReadAllText((Resolve-Path -LiteralPath $f).Path) -match '(?im)^set .BASALT_CONDA_ENV=([^\x22]+)'){ $n=$Matches[1] }; break }}; $h='.\Find-Conda.ps1'; if(!(Test-Path -LiteralPath $h)){$h='.\windows\Find-Conda.ps1'}; & $h -EnvName $n"') do set "BASALT_PYTHON=%%P"
if not defined BASALT_PYTHON (
    echo [LOI] Khong tim thay Python. Hay chay install.bat truoc.
    popd
    pause
    exit /b 1
)
"%BASALT_PYTHON%" -I -B internet_gateway.py %*
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" (pause) else if "%~1"=="" pause
exit /b %RESULT%
