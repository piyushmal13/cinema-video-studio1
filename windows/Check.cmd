@echo off
setlocal
cd /d "%LOCALAPPDATA%\IFX Studio" || exit /b 1
"venv\Scripts\python.exe" -m ifx.compat
if errorlevel 1 echo Local planner unavailable. See the message above.
pause
