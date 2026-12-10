@echo off
rem Prices the BOM of a KiCad project with KiCost (needs: pip install kicost, and kicost --setup).
rem Drag a project folder or .kicad_pro file onto this file, or run:
rem   kicost_bom.cmd "C:\path\to\project" [more projects] [-n 100] [--currency EUR] [--check]
setlocal
if "%~1"=="" (
    echo Drag a KiCad project folder or .kicad_pro file onto kicost_bom.cmd,
    echo or run:  kicost_bom.cmd "C:\path\to\project" [-n 100] [--check]
    echo.
    pause
    exit /b 1
)
where py >nul 2>nul && (
    py -3 "%~dp0tools\kicost_bom.py" %*
) || (
    python "%~dp0tools\kicost_bom.py" %*
)
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
