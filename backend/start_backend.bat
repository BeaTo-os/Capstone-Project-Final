@echo off
setlocal
cd /d "%~dp0"

set PG_BIN=%LOCALAPPDATA%\sdrs-postgres\pgsql16\pgsql\bin
set PG_DATA=%LOCALAPPDATA%\sdrs-postgres\data16
set PG_LOG=%LOCALAPPDATA%\sdrs-postgres\logfile16.txt

"%PG_BIN%\pg_ctl.exe" -D "%PG_DATA%" status >nul 2>&1
if errorlevel 1 (
  echo Starting PostgreSQL 16 on port 5433...
  "%PG_BIN%\pg_ctl.exe" -D "%PG_DATA%" -l "%PG_LOG%" start
  if errorlevel 1 (
    echo Failed to start PostgreSQL. Last log lines:
    powershell -NoProfile -Command "Get-Content -Tail 20 '%PG_LOG%'"
    exit /b 1
  )
) else (
  echo PostgreSQL 16 is already running on port 5433.
)

echo Starting Django at http://127.0.0.1:8000/
".\venv\Scripts\python.exe" manage.py runserver 0.0.0.0:8000
