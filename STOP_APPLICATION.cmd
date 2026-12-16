@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0SETUP.ps1" -Action Stop %*
exit /b %errorlevel%
