@echo off
setlocal
cd /d "%~dp0"

set SRC=%~dp0..\..\valex\HTML\dist\assets
set DEST=%~dp0static\valex

if not exist "%SRC%\css" (
  echo Valex assets not found at:
  echo   %SRC%
  echo Place the course Valex template at MOBILE APPDEV\valex and run this again.
  exit /b 1
)

if not exist "%DEST%" mkdir "%DEST%"
echo Copying Valex assets...
xcopy "%SRC%" "%DEST%" /E /I /Y >nul
echo Done. Valex files are in backend\static\valex
