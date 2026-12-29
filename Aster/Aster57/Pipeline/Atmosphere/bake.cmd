@echo off
setlocal
pushd "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
cl /nologo /EHsc /O2 /fp:fast /openmp /std:c++17 CloudField.cpp
if errorlevel 1 exit /b 1
CloudField.exe
popd
