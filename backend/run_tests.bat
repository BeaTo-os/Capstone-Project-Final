@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_local_postgres.ps1"
if errorlevel 1 exit /b 1
venv\Scripts\python.exe manage.py test
