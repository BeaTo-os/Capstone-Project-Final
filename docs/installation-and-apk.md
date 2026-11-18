# Installation, APK, and demonstration

## Prerequisites

- Windows 10/11
- Python 3.14 with the project `backend/venv`
- PostgreSQL 16 binaries already initialized at `%LOCALAPPDATA%\sdrs-postgres\` (port **5433**, separate from Odoo on 5432)
- Flutter SDK at `%LOCALAPPDATA%\flutter` (3.50.0)
- Course **Valex** folder at `MOBILE APPDEV\valex`
- For Android APK only: **Android Studio** + Android SDK + a device or emulator

## Backend

From Command Prompt:

```bat
cd student-document-system\backend
copy_valex_assets.bat
start_backend.bat
```

`start_backend.bat` starts PostgreSQL 16 if needed and runs:

```bat
venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

If this is a new machine after cloning:

```bat
cd student-document-system\backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
REM edit .env with the local DB password
copy_valex_assets.bat
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py seed_catalog
venv\Scripts\python.exe manage.py createsuperuser
start_backend.bat
```

PowerShell may block `.ps1` files. Use the `.bat` starters instead.

## Flutter — Chrome (current lab setup)

Django must already be running.

```powershell
$env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
cd student-document-system\mobile
flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5173
```

The web app calls `http://127.0.0.1:8000/api`.

## Flutter — Android emulator / APK

Install Android Studio, accept the SDK license, then:

```powershell
$env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
flutter doctor
cd student-document-system\mobile
flutter pub get
flutter run
```

Emulator API URL is `http://10.0.2.2:8000/api` (built into the app).

Physical phone on the same Wi-Fi:

```powershell
flutter run --dart-define=API_BASE=http://YOUR_PC_LAN_IP:8000/api
```

Also add that PC IP to `DJANGO_ALLOWED_HOSTS` in `.env`.

### Release APK

```powershell
cd student-document-system\mobile
flutter build apk --release
```

Output: `mobile\build\app\outputs\flutter-apk\app-release.apk`

Install on a phone, keep Django reachable (`0.0.0.0:8000` plus the phone’s API base URL). **This step is blocked until Android Studio/SDK is installed.** Chrome is only a stand-in for UI testing.

## Mandatory end-to-end demo script

1. Start backend with `start_backend.bat`.
2. Student logs in on Flutter and submits a Certificate of Enrollment with a PDF ID.
3. Confirm the row in PostgreSQL / Valex **Requests** with number `REQ-YYYY-NNNNN`.
4. Staff accepts in Valex, marks ready, records campus pickup.
5. Student opens the same request in Flutter and reads **Ready for Release** / **Released** plus instructions.

## Deployment note

This build is a **local demonstration**. A public host (for example a lab VM) still needs: PostgreSQL, `DEBUG=False`, a secret key, HTTPS or a cleartext exception, and the phone pointed at that host. Git does not include `.env` or uploaded media.
