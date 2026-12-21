@echo off
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%PY%" goto install
py.exe -3.12 -V >nul 2>&1
if not errorlevel 1 goto launcher
echo Installing official Python 3.12 for this account with Windows Package Manager.
winget.exe install --id Python.Python.3.12 --exact --scope user
if not exist "%PY%" goto missing
:install
"%PY%" setup.py
goto done
:launcher
py.exe -3.12 setup.py
goto done
:missing
echo Install 64-bit Python 3.12 from python.org with the launcher and run Install again.
:done
if errorlevel 1 echo Setup did not complete. Check the error above.
pause
