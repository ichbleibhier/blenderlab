@echo off
REM Post one video right now (outside the schedule).
cd /d "%~dp0post"
set "PY="
if exist "C:\blender\4.2\python\bin\python.exe" set "PY=C:\blender\4.2\python\bin\python.exe"
if not defined PY set "PY=python"
"%PY%" post_now.py %*
echo.
pause
