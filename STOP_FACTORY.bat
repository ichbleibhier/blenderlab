@echo off
REM Stop the factory after the current video finishes.
cd /d "%~dp0"
echo stop> STOP
echo Factory will stop after the current video.
pause
