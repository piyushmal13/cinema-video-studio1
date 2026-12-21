@echo off
echo First send /unpairwindows in your Telegram chat. The companion exits after three denied polls.
powershell.exe -NoProfile -Command "Remove-Item -LiteralPath (Join-Path ([Environment]::GetFolderPath('Startup')) 'IFX Studio.lnk'),(Join-Path $env:LOCALAPPDATA 'IFX Studio\device.dat') -Force -ErrorAction SilentlyContinue"
echo Saved films are still in %LOCALAPPDATA%\IFX Studio\out
pause
