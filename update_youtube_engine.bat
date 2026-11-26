@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [*] تحديث محرك يوتيوب (yt-dlp)...
.venv\Scripts\python -m pip install -U "yt-dlp[default]"
pause
