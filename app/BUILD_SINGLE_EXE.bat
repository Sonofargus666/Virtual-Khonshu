@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_single_exe_windows.ps1"
set RESULT=%ERRORLEVEL%
if not "%RESULT%"=="0" echo Build or startup smoke test failed. Do not distribute an untested executable.
pause
exit /b %RESULT%
