@echo off
rem Build Studio into dist\NeedleStudio\NeedleStudio.exe (see WINDOWS.md).
rem First run creates .build and downloads PyInstaller, Pillow and pyembroidery from PyPI.
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".build\Scripts\python.exe" (
  python -m venv .build || exit /b 1
  ".build\Scripts\python.exe" -m pip install -q pyinstaller -r studio-requirements.txt || exit /b 1
)
".build\Scripts\python.exe" -m PyInstaller --noconfirm --windowed --onedir --name NeedleStudio ^
  --distpath dist --workpath .build\work --specpath .build --paths . studio.py || exit /b 1
echo.
echo Done: dist\NeedleStudio\NeedleStudio.exe (keep it next to the _internal folder)
