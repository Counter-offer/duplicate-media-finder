@echo off
setlocal
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "DuplicateMediaFinder" --collect-all PIL --distpath . --workpath build\pyinstaller --specpath build "duplicate_media_finder.pyw"
if errorlevel 1 exit /b 1
echo.
echo Build complete: DuplicateMediaFinder.exe
endlocal
