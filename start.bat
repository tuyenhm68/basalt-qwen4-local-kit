@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "BASALT_CHECK_UPDATES=0"
if not "%~2"=="" goto extra
if /i "%~1"=="--help" goto help
if /i "%~1"=="-h" goto help
if "%~1"=="/?" goto help
set "BENCHMARK="
if /i "%~1"=="benchmark" set "BENCHMARK=1"
if /i "%~1"=="reset" (
    set "BENCHMARK=reset"
    goto server
)
if defined BENCHMARK goto validate
if not "%~1"=="" if /i not "%~1"=="start" set "MAX_CONTEXT=%~1"
:validate
if not defined MAX_CONTEXT goto server
set "TOKENS="
for /f %%T in ('powershell.exe -NoProfile -Command "if ($env:MAX_CONTEXT -match '\A([1-9][0-9]{0,6})([KM]?)\z') { $n=[long]$Matches[1]; if ($Matches[2] -eq 'K') {$n*=1024} elseif ($Matches[2] -eq 'M') {$n*=1048576}; if ($n -ge 8192 -and $n -le 1048576) {$n} }"') do set "TOKENS=%%T"
if not defined TOKENS goto invalid
set "MAX_CONTEXT=%TOKENS%"
:server
set "SERVER=kit\Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=Start-Qwen4.bat"
if not exist "%SERVER%" set "SERVER=run_qwen.bat"
if not exist "%SERVER%" (
    echo [LOI] Chua cai Basalt. Hay chay install.bat truoc.
    popd
    if "%~1"=="" pause
    exit /b 1
)
if defined BENCHMARK goto launch
findstr /i /r /b /c:"[ @	]*set[ 	][ 	]*.MAX_CONTEXT=" /c:"[ @	]*set[ 	][ 	]*MAX_CONTEXT=" "%SERVER%" >nul
if errorlevel 2 goto upgrade_failed
if errorlevel 1 goto launch
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "windows\Upgrade-Launcher.ps1" "%SERVER%"
if not errorlevel 1 goto launch
:upgrade_failed
    echo [LOI] Khong the nang cap launcher. Kiem tra quyen ghi va dong MAX_CONTEXT. 1>&2
    popd
    exit /b 2
:launch
if not defined BENCHMARK if not exist "kit\local_panel.py" goto direct
set "PANEL_PY="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$n='basalt'; if((Get-Content -LiteralPath $env:SERVER -Raw) -match '(?im)^set .BASALT_CONDA_ENV=([^\x22]+)'){$n=$Matches[1]}; foreach($h in '.\kit\Find-Conda.ps1','.\Find-Conda.ps1','.\windows\Find-Conda.ps1'){if(Test-Path -LiteralPath $h){ & $h -EnvName $n; break }}"') do set "PANEL_PY=%%P"
if defined BENCHMARK goto bench
if not defined PANEL_PY goto direct
"%PANEL_PY%" -I -B kit\local_panel.py "%SERVER%"
goto done
:bench
if not defined PANEL_PY (
    echo [ERROR] Benchmark requires the Basalt Python environment. Run install.bat. 1>&2
    popd
    exit /b 1
)
set "BASALT_PLE_CACHED=1"
if "%BENCHMARK%"=="reset" (
    "%PANEL_PY%" -I -B kit\benchmark.py --reset
    goto done
)
"%PANEL_PY%" -I -B kit\benchmark.py "%SERVER%"
goto done
:direct
echo [CANH BAO] Kiem tra kit\local_panel.py va Conda. Chay Basalt khong co Control Panel. 1>&2
call "%SERVER%"
:done
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
:extra
echo [ERROR] Too many arguments. Write 512K without a space.
goto usage_error
:invalid
echo [ERROR] Invalid context size. Check the argument or MAX_CONTEXT.
:usage_error
set "RESULT=2"
goto usage
:help
set "RESULT=0"
:usage
echo Usage: start.bat [context]
echo Enter a whole number from 8192 to 1048576 tokens, or use 8K to 1M.
echo Examples:
echo   start.bat              Reuse or benchmark settings, then start Basalt
echo   start.bat benchmark    Rerun tests, save the fastest settings and exit
echo   start.bat reset        Use defaults until the next manual benchmark
echo   start.bat 512K         Use 524288 tokens
echo   start.bat 524288       Same as 512K
echo   .\start.bat 512K       PowerShell
popd
exit /b %RESULT%
