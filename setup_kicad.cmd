@echo off
rem Registers the GOcontroll library in KiCad 10 (close KiCad first).
rem Extra arguments are passed on, e.g.:  setup_kicad.cmd --dry-run
setlocal
set "KIPY=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if exist "%KIPY%" (
    "%KIPY%" "%~dp0tools\setup_kicad.py" %*
) else (
    py -3 "%~dp0tools\setup_kicad.py" %*
)
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
