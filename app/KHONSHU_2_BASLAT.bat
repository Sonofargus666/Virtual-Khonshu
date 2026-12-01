@echo off
setlocal
cd /d "%~dp0"
title Virtual Khonshu 2.28.30 - Thebes Protocol
REM Close older Khonshu versions normally before launching. Do not kill unrelated processes.
py -3 "%~dp0virtual_khonshu_v225.py"
if errorlevel 1 (
 echo.
 echo Virtual Khonshu 2.28.30 could not start.
 echo Install dependencies with: py -m pip install -r requirements.txt
 echo Check Ollama with: ollama list
 echo If there is a crash, open SHOW_ERROR_LOG.bat
 pause
)
endlocal
