@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
if /i "%~1"=="--review-only" goto review
call "%~dp0.\05-Audit.cmd"
if errorlevel 1 exit /b 1
call "%~dp0.\32-SilkAudit.cmd"
if errorlevel 1 exit /b 2
:review
"%ASTER_PYTHON%" "%~dp0Tools\nocturne_audit.py"
exit /b %errorlevel%
