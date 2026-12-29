@echo off
setlocal
cd /d "%~dp0"
python "%~dp0Tools\sync_shaders.py"
if errorlevel 1 exit /b 1
echo In Unreal Editor run: recompileshaders changed
exit /b 0
