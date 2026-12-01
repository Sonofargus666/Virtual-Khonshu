@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0khonshu_error.log" start "" notepad.exe "%~dp0khonshu_error.log"
if exist "%LOCALAPPDATA%\VirtualKhonshu\khonshu_error.log" start "" notepad.exe "%LOCALAPPDATA%\VirtualKhonshu\khonshu_error.log"
if exist "%TEMP%\VirtualKhonshu\khonshu_error.log" start "" notepad.exe "%TEMP%\VirtualKhonshu\khonshu_error.log"
if exist "%~dp0khonshu_launcher.log" start "" notepad.exe "%~dp0khonshu_launcher.log"
if exist "%LOCALAPPDATA%\VirtualKhonshu\khonshu_launcher.log" start "" notepad.exe "%LOCALAPPDATA%\VirtualKhonshu\khonshu_launcher.log"
if exist "%TEMP%\VirtualKhonshu\khonshu_launcher.log" start "" notepad.exe "%TEMP%\VirtualKhonshu\khonshu_launcher.log"
echo Look for the latest traceback in the files opened above.
pause
