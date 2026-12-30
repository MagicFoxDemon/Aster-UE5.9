@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -RenderOffscreen -unattended "-ExecutePythonScript=%~dp0Pipeline\Bloom\BloomLab.py" "-abslog=%~dp0Logs\bloom-material.log" %*
if errorlevel 1 exit /b 4
findstr /C:"BLOOM_MATERIALS_COMPLETE" "%~dp0Logs\bloom-material.log" >nul || exit /b 5
exit /b 0
