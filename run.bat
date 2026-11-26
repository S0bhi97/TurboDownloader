@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv (
    echo [*] اول تشغيل: جاري تثبيت المكتبات...
    python -m venv .venv || (echo لازم تثبت Python 3.10+ من python.org & pause & exit /b)
    .venv\Scripts\python -m pip install --upgrade pip
    .venv\Scripts\python -m pip install -r requirements.txt
)
start "" .venv\Scripts\pythonw main.py %*
