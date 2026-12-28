@echo off
cd /d "%~dp0"
start "" http://127.0.0.1:8765
python room.py serve
if errorlevel 1 timeout /t 5
