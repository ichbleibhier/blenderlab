@echo off
REM One-time setup: phone review site, notifications, YouTube, TikTok, background poster.
cd /d "%~dp0"
for %P in ("C:\blender\4.2\python\bin\python.exe") do if exist %P (%P setup.py & goto done)
for /d %D in ("C:\Program Files\Blender Foundation\*") do for /d %V in ("%D\*") do if exist "%V\python\bin\python.exe" ("%V\python\bin\python.exe" setup.py & goto done)
python setup.py
:done
pause
