@echo off
setlocal
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
if not exist "_build" mkdir "_build"
cl /nologo /EHsc /O2 /fp:precise /std:c++17 /D_CRT_SECURE_NO_WARNINGS /Fo:_build\Cumulus.obj /Fe:_build\Cumulus.exe Cumulus.cpp
if errorlevel 1 exit /b 2
"_build\Cumulus.exe"
exit /b %errorlevel%
