@echo off
setlocal
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\start-pos.ps1" %*
set "setup_exit=%errorlevel%"
if not "%setup_exit%"=="0" if "%~1"=="" pause
exit /b %setup_exit%
