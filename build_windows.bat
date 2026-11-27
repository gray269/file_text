@echo off
setlocal
cd /d "%~dp0"

echo Installation de PyInstaller...
py -m pip install --upgrade pip
if errorlevel 1 goto error
py -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto error

echo Creation de PHEA_QIA_Converter.exe...
py -m PyInstaller --clean --noconfirm --onefile --windowed --name PHEA_QIA_Converter --add-data "assets/exosens_wordmark.png;assets" --add-data "assets/exosens_icon.png;assets" app.py
if errorlevel 1 goto error

echo.
echo Application creee : dist\PHEA_QIA_Converter.exe
pause
exit /b 0

:error
echo.
echo La creation a echoue. Verifiez Python et la connexion internet, puis relancez ce fichier.
pause
exit /b 1
