@echo off
REM Gera dist\Ponte\Ponte.exe
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --windowed --name Ponte --collect-all soundcard --collect-all edge_tts main.py
echo.
echo Pronto: dist\Ponte\Ponte.exe
pause
