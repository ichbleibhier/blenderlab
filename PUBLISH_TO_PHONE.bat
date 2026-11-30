@echo off
REM Publish any finished videos to the phone review site now.
cd /d "%~dp0post"
set "PY="
if exist "C:\blender\4.2\python\bin\python.exe" set "PY=C:\blender\4.2\python\bin\python.exe"
if not defined PY if exist "C:\Program Files\Blender Foundation\Blender 4.2\4.2\python\bin\python.exe" set "PY=C:\Program Files\Blender Foundation\Blender 4.2\4.2\python\bin\python.exe"
if not defined PY (where py >nul 2>nul && set "PY=py")
if not defined PY set "PY=python"
echo Using Python: %PY%
"%PY%" publish.py
echo.
pause
