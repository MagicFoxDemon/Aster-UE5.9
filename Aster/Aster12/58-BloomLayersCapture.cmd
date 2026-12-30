@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
if /i "%~1"=="Rebuild" (
    "%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -LayersReimport -RenderOffscreen -unattended "-ExecutePythonScript=%~dp0Pipeline\Bloom\Layers\LayersLab.py" "-abslog=%~dp0Logs\layers-material.log"
    if errorlevel 1 exit /b 4
    findstr /C:"BLOOM_LAYERS_COMPLETE" "%~dp0Logs\layers-material.log" >nul || exit /b 4
)
call :shot Before -BloomCompare
if errorlevel 1 exit /b 5
call :shot After -BloomLayers
if errorlevel 1 exit /b 6
set "dest=%~dp0Aster\Saved\BloomLayers"
"%ASTER_PYTHON%" "%~dp0Tools\bloom_layers_check.py" "%dest%" || exit /b 7
"%ASTER_PYTHON%" "%~dp0Tools\bloom_layers_review.py" "%dest%" || exit /b 8
"%ASTER_PYTHON%" "%~dp0Tools\bloom_layers_review.py" "%dest%" --verify
exit /b %errorlevel%
:shot
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -BloomAudit %2 "-abslog=%~dp0Logs\bloom-layers-%1.log"
if errorlevel 1 exit /b 5
findstr /C:"BLOOM_DONE %1 17" "%~dp0Logs\bloom-layers-%1.log" >nul || exit /b 6
findstr /C:"Failed to compile Material" /C:"BLOOM_FAILED" /C:"LogShaderCompilers: Error" "%~dp0Logs\bloom-layers-%1.log" >nul && exit /b 7
exit /b 0
