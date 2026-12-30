@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
set "AsterUE=%ASTER_UE59%\Engine"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -RenderOffscreen -unattended -NoSound -NoCrashDialog -culture=en "-ExecutePythonScript=%~dp0Pipeline\Liquid\LiquidLab.py" "-abslog=%~dp0Logs\liquid-lab.log" %*
if errorlevel 1 exit /b 4
findstr /c:"LIQUID_ASSETS_OK" "Logs\liquid-lab.log" >nul || exit /b 5
findstr /c:"Failed to compile Material /Game/Liquid/" "Logs\liquid-lab.log" >nul && exit /b 6
exit /b 0
