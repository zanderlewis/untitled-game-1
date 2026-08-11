@echo off
setlocal
cd /d "%~dp0"

py -3.12 -m venv .venv-windows
if errorlevel 1 goto :error

call .venv-windows\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

python -m PyInstaller --noconfirm --clean UntitledGame1.spec
if errorlevel 1 goto :error

copy /Y WINDOWS_README.txt dist\UntitledGame1\README.txt
powershell -NoProfile -Command "Compress-Archive -Path 'dist\UntitledGame1' -DestinationPath 'dist\UntitledGame1-Windows-x64.zip' -Force"
if errorlevel 1 goto :error

echo.
echo Build complete: dist\UntitledGame1-Windows-x64.zip
exit /b 0

:error
echo.
echo Windows build failed.
exit /b 1
