@echo off
cd /d "%~dp0"
python app\server.py --open %*
exit /b %errorlevel%
