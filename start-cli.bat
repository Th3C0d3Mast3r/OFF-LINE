@echo off
cd /d "%~dp0"
python app\cli.py %*
exit /b %errorlevel%
