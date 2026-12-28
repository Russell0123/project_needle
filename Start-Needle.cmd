@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "entry=desktop.py"
set "probe=import tkinter"
if /i "%~1"=="studio" goto studio
if /i "%~1"=="check" goto check
goto system

:studio
set "entry=studio.py"
set "probe=import tkinter; from PIL import Image, ImageTk, ImageOps, ImageDraw, ImageFont"
goto project

:check
set "entry=check_windows.py"
set "probe=import sys"

:project
if /i "%~1"=="check" if exist ".studio\Scripts\python.exe" echo Checking project Python first. For system Python run python -B check_windows.py
if not exist ".studio\Scripts\python.exe" goto system
".studio\Scripts\python.exe" -B -c "import sys; assert sys.version_info >= (3, 10); %probe%" >nul 2>&1
if errorlevel 1 goto system
".studio\Scripts\python.exe" -B "%entry%"
goto done

:system
python -B -c "import sys; assert sys.version_info >= (3, 10); %probe%" >nul 2>&1
if errorlevel 1 goto launcher
python -B "%entry%"
goto done

:launcher
py -3 -B -c "import sys; assert sys.version_info >= (3, 10); %probe%" >nul 2>&1
if errorlevel 1 goto missing
py -3 -B "%entry%"
goto done

:missing
echo No usable Python for %entry%. See WINDOWS.md and run python -B check_windows.py
pause
exit /b 1

:done
set "rc=%errorlevel%"
if /i "%~1"=="check" goto show
if "%rc%"=="0" exit /b 0
echo Launch failed. See WINDOWS.md
:show
pause
exit /b %rc%
