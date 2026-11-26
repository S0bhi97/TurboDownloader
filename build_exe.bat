@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv (
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\python -m pip install pyinstaller
.venv\Scripts\python -m PyInstaller --noconfirm --windowed --name TurboDownloader ^
  --icon icon.ico --collect-all yt_dlp --collect-all yt_dlp_ejs --collect-all imageio_ffmpeg main.py
echo.
echo [OK] البرنامج جاهز في: dist\TurboDownloader\TurboDownloader.exe
pause
