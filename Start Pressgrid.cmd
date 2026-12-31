@echo off
cd /d "%~dp0"
python web.py --port 0
if errorlevel 1 pause
