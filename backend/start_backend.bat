@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
  echo Virtual environment not found. Run:
  echo   python -m venv venv
  echo   venv\Scripts\python.exe -m pip install -r requirements.txt
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_local_postgres.ps1"
if errorlevel 1 exit /b 1

venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
