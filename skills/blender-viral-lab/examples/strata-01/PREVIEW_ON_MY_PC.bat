@echo off
REM Quick low-res preview render (540x960) to check motion before the full render.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0render_on_pc.ps1" -Preview %*
echo.
pause
