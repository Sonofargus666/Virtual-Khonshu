@echo off
setlocal
cd /d "%~dp0"
title Virtual Khonshu - Startup diagnostics
py -3 -c "import sys; import pygame; from PIL import Image, ImageTk; import tkinter; print(sys.executable)"
if errorlevel 1 (
 echo Python, Pygame, Pillow or Tk could not be loaded.
 pause
 exit /b 1
)
py -3 -u "%~dp0virtual_khonshu_v225.py" > "%~dp0khonshu_diagnostic.log" 2>&1
set RESULT=%ERRORLEVEL%
type "%~dp0khonshu_diagnostic.log"
echo Exit code: %RESULT%
pause
exit /b %RESULT%
