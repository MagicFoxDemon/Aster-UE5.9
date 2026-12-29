@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
if exist "%~dp0Aster\Saved\Aster\timing.csv" (
    "%ASTER_PYTHON%" "%~dp0Tools\timing.py"
    if errorlevel 1 exit /b 3
)
"%ASTER_PYTHON%" "%~dp0Tools\review.py"
if errorlevel 1 exit /b 4
"%ASTER_PYTHON%" "%~dp0Tools\thumbs.py"
exit /b %errorlevel%
