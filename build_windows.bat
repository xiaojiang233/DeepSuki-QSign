@echo off
setlocal
where cl.exe >nul 2>&1
if errorlevel 1 (
  echo Run this script from an x64 Visual Studio Developer Command Prompt.
  exit /b 1
)
if not exist bin mkdir bin
cl /nologo /std:c++17 /EHsc /O2 /MT /Fe:bin\qsign_worker.exe /Fo:bin\qsign_worker.obj src\qsign_worker.cpp
exit /b %errorlevel%
