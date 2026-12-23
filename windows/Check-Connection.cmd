@echo off
setlocal
cd /d "%LOCALAPPDATA%\IFX Studio" || exit /b 1
"venv\Scripts\python.exe" -m ifx.check_pc
pause
