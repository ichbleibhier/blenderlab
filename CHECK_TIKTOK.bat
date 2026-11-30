@echo off
REM Diagnose TikTok posting.
cd /d "%~dp0post"
set "PY="
if exist "C:\blender\4.2\python\bin\python.exe" set "PY=C:\blender\4.2\python\bin\python.exe"
if not defined PY set "PY=python"
"%PY%" check_tiktok.py
echo.
pause
