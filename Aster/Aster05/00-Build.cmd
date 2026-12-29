@echo off
setlocal
cd /d "%~dp0"
set "UE_SDKS_ROOT=%~dp0..\Aster59\BuildTools\AutoSDK"
set "AsterUE=%~dp0..\UE_5.9\Engine"
if not exist "%AsterUE%\Build\InstalledBuild.txt" exit /b 2
python "%~dp0Tools\sync_shaders.py"
if errorlevel 1 exit /b 3
call "%AsterUE%\Build\BatchFiles\Build.bat" AsterEditor Win64 Development "-Project=%~dp0Aster\Aster.uproject" -NoEngineChanges -NoHotReloadFromIDE -MaxParallelActions=10 "-Log=%~dp0Logs\build.log"
exit /b %errorlevel%
