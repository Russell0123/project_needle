@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0..\review" || exit /b 1
if not exist "review_start.py" exit /b 1
if not exist ".studio\Scripts\pythonw.exe" exit /b 1
start "" "%CD%\.studio\Scripts\pythonw.exe" -E -B "%CD%\review_start.py"
