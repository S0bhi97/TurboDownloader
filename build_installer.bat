@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/4] Installing libraries...
if not exist .venv (
    python -m venv .venv || (echo Install Python from python.org first & pause & exit /b 1)
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || (pause & exit /b 1)

echo [2/4] Building EXE...
.venv\Scripts\python -m PyInstaller --noconfirm --windowed --name TurboDownloader ^
  --icon icon.ico --collect-all yt_dlp --collect-all yt_dlp_ejs --collect-all imageio_ffmpeg main.py || (pause & exit /b 1)

echo [3/4] Adding Deno (for YouTube)...
where deno >nul 2>nul || winget install -e --id DenoLand.Deno --accept-package-agreements --accept-source-agreements
for /f "delims=" %%i in ('where deno 2^>nul') do copy /y "%%i" dist\TurboDownloader\deno.exe >nul

echo [4/4] Building installer (Arabic / English)...
set MAKENSIS="%ProgramFiles(x86)%\NSIS\makensis.exe"
if not exist %MAKENSIS% (
    winget install -e --id NSIS.NSIS --accept-package-agreements --accept-source-agreements
)
if not exist installer_output mkdir installer_output
%MAKENSIS% installer.nsi || (pause & exit /b 1)
echo.
echo  [OK] installer_output\TurboDownloader-Setup.exe
explorer installer_output
pause
