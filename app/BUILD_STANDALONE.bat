@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_standalone_windows.ps1"
set RESULT=%ERRORLEVEL%
if not "%RESULT%"=="0" echo Build or startup smoke test failed. See build output above.
pause
exit /b %RESULT%
