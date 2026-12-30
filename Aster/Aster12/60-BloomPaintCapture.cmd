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
set "paint=%~dp0Pipeline\Bloom\Layers\Paint"
if /i "%~1"=="Rebuild" (
    "%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -RenderOffscreen -unattended "-ExecutePythonScript=%paint%\PaintLab.py" "-abslog=%~dp0Logs\paint-material.log"
    if errorlevel 1 exit /b 4
    findstr /C:"PAINT_READY" "%~dp0Logs\paint-material.log" >nul || exit /b 4
)
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -BloomAudit -BloomLayers -BloomPaint "-abslog=%~dp0Logs\bloom-paint.log"
if errorlevel 1 exit /b 5
findstr /C:"BLOOM_DONE After 17" "%~dp0Logs\bloom-paint.log" >nul || exit /b 6
findstr /C:"Failed to compile Material" /C:"BLOOM_FAILED" /C:"LogShaderCompilers: Error" "%~dp0Logs\bloom-paint.log" >nul && exit /b 7
set "dest=%~dp0Aster\Saved\BloomPaint"
"%ASTER_PYTHON%" "%~dp0Tools\paint_sets.py" "%dest%" "%~dp0Review\BloomLayers" "%dest%\After" || exit /b 8
"%ASTER_PYTHON%" "%~dp0Tools\paint_review.py" "%dest%" || exit /b 9
"%ASTER_PYTHON%" "%~dp0Tools\paint_review.py" "%dest%" --verify
exit /b %errorlevel%
