@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PATH=%~dp0runtime;%~dp0runtime\Library\bin;%SystemRoot%\System32;%SystemRoot%"
"runtime\python.exe" -X utf8 -I "scripts\start_portable.py" %*
if errorlevel 1 pause
