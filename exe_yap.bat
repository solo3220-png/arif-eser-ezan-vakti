@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/3] Gerekli paketler kuruluyor...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
echo [2/3] Ikon olusturuluyor...
python ezan_vakti.py --ikon
echo [3/3] EXE derleniyor (birkac dakika surebilir)...
python -m PyInstaller --noconfirm --onefile --windowed --name "ArifESER_EzanVakti" --icon ikon.ico ezan_vakti.py
echo.
echo Bitti! EXE dosyasi: dist\ArifESER_EzanVakti.exe
pause
