@echo off
setlocal
cd /d "%~dp0"

set PG_BIN=%LOCALAPPDATA%\sdrs-postgres\pgsql16\pgsql\bin
set PG_DATA=%LOCALAPPDATA%\sdrs-postgres\data16
set PG_LOG=%LOCALAPPDATA%\sdrs-postgres\logfile16.txt

"%PG_BIN%\pg_ctl.exe" -D "%PG_DATA%" status >nul 2>&1
if errorlevel 1 (
  "%PG_BIN%\pg_ctl.exe" -D "%PG_DATA%" -l "%PG_LOG%" start
)

".\venv\Scripts\python.exe" manage.py test --verbosity 2
