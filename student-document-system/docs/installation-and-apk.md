# Installation, APK, and Local Setup Guide

## 1. Prerequisites

- Windows 10/11
- Python `3.14` with virtual environment at `student-document-system\backend\venv`
- PostgreSQL `16` binaries initialized at `%LOCALAPPDATA%\sdrs-postgres\` (configured on port `5433` in `.env`, fallback `5432` in `settings.py`)
- Flutter SDK `3.50.0` (Dart `3.14.0`) at `%LOCALAPPDATA%\flutter`
- Course **Valex** assets copied from `MOBILE APPDEV\valex` into `backend\static\valex`
- *(Optional, required only for Android APK builds)* Android Studio + Android SDK + device/emulator

## 2. Backend & PostgreSQL Setup

From Command Prompt:

```bat
cd student-document-system\backend
copy_valex_assets.bat
start_backend.bat
```

`start_backend.bat` starts PostgreSQL 16 on port `5433` and runs `venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000`.

### Fresh Machine Setup

```bat
cd student-document-system\backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
REM Set DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT=5433 in .env
powershell -ExecutionPolicy Bypass -File start_local_postgres.ps1
venv\Scripts\python.exe create_postgres_db.py
copy_valex_assets.bat
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py seed_demo_data --reset
start_backend.bat
```

## 3. Running Flutter in Chrome (Verified Web Target)

With Django running on `http://127.0.0.1:8000`:

```powershell
$env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
cd student-document-system\mobile
flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5173
```

`ApiConfig.baseUrl` automatically resolves to `http://127.0.0.1:8000/api` on web (`kIsWeb`), matching the `CORS_ALLOWED_ORIGINS` list in `backend/.env.example`.

## 4. Running Flutter on Android Emulator / Device & APK Notes

- **Android Emulator:** `ApiConfig.baseUrl` resolves to `http://10.0.2.2:8000/api` when `!kIsWeb`. `AndroidManifest.xml` configures `INTERNET` and `android:usesCleartextTraffic="true"` for local HTTP API traffic.
- **Physical Device on Same LAN:** Add the PC LAN IP to `DJANGO_ALLOWED_HOSTS` in `.env` and pass `--dart-define=API_BASE=http://<PC_LAN_IP>:8000/api`.
- **Release APK Build:**
  ```powershell
  cd student-document-system\mobile
  flutter build apk --release
  ```
  - **Build & Signing Caveat:** Building an APK requires Android Studio / Android SDK (not installed on this workstation, so `flutter build apk --release` has not been executed). Additionally, `mobile/android/app/build.gradle.kts` currently retains a `TODO` debug signing configuration for release builds (`signingConfig = signingConfigs.getByName("debug")`) and should be updated with a release keystore prior to production distribution.

## 5. End-to-End Demonstration

See [Sample Records and End-to-End Demonstration Guide](sample-records-and-demo-guide.md) for demo credentials, `REQ-2026-00001..00007` seed records, and walkthrough steps.
