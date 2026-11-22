@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0download-mp3.ps1"
exit /b %errorlevel%