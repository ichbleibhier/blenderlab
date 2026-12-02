@echo off
REM Re-send approved videos that never reached your TikTok inbox.
cd /d "%~dp0post"
set "PY="
if exist "C:\blender\4.2\python\bin\python.exe" set "PY=C:\blender\4.2\python\bin\python.exe"
if not defined PY set "PY=python"
"%PY%" tiktok_catchup.py
echo.
pause
