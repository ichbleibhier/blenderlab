@echo off
REM Publish any finished videos to the phone review site now.
cd /d "%~dp0post"
if exist "C:\blender\4.2\python\bin\python.exe" ("C:\blender\4.2\python\bin\python.exe" publish.py) else (python publish.py)
pause
