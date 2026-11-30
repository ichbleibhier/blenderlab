@echo off
REM satisfy.exe factory: renders every new animation automatically, overnight / forever.
REM Stop: double-click STOP_FACTORY.bat (finishes the current video first) or close the window; rerun resumes.
cd /d "%~dp0"
if exist STOP del STOP
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0factory_runner.ps1" %*
echo.
pause
