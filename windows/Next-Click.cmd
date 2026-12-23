@echo off
setlocal
cd /d "%LOCALAPPDATA%\IFX Studio" || exit /b 1
set "IFX_LOCAL_ONLY=1"
set "VIDEO_DIR=out\desktop\next-click-%RANDOM%-%RANDOM%"
"venv\Scripts\python.exe" -u -m ifx.render --brief "/film next click" --output "%VIDEO_DIR%"
if errorlevel 1 (
  echo Render failed. Check the message above.
) else (
  start "" "%VIDEO_DIR%\final.mp4"
)
pause
