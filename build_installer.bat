@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/3] تجهيز المكتبات...
if not exist .venv (
    python -m venv .venv || (echo لازم تثبت Python من python.org & pause & exit /b 1)
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || (pause & exit /b 1)

echo [2/3] بناء البرنامج EXE...
.venv\Scripts\python -m PyInstaller --noconfirm --windowed --name TurboDownloader ^
  --icon icon.ico --collect-all yt_dlp --collect-all yt_dlp_ejs --collect-all imageio_ffmpeg main.py || (pause & exit /b 1)

echo [3/3] عمل ملف التثبيت Setup...
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% (
    echo Inno Setup مش متثبت - جاري تثبيته...
    winget install -e --id JRSoftware.InnoSetup --accept-package-agreements --accept-source-agreements
    set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
)
%ISCC% installer.iss || (pause & exit /b 1)
echo.
echo ===========================================================
echo  [OK] ملف التثبيت جاهز: installer_output\TurboDownloader-Setup.exe
echo ===========================================================
explorer installer_output
pause
