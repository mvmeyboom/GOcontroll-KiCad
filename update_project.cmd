@echo off
rem Updates a KiCad project made with an older GOcontroll library (close the project in KiCad first).
rem Drag a project folder or .kicad_pro file onto this file, or run:
rem   update_project.cmd "C:\path\to\project" [--dry-run]
setlocal
if "%~1"=="" (
    echo Drag a KiCad project folder or .kicad_pro file onto update_project.cmd,
    echo or run:  update_project.cmd "C:\path\to\project" [--dry-run]
    echo.
    pause
    exit /b 1
)
set "KIPY=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if exist "%KIPY%" (
    "%KIPY%" "%~dp0tools\update_project.py" %*
) else (
    py -3 "%~dp0tools\update_project.py" %*
)
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
