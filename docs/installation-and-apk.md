# Installation, PostgreSQL Setup, and APK Build

## 1. Prerequisites
- Python 3.12+ (developed on 3.14), PostgreSQL 16, Flutter 3.50 (Dart 3.14)
- For the APK: Android Studio or the Android command-line SDK (platform 34+, build-tools, JDK 17)

## 2. PostgreSQL
The project uses PostgreSQL only (never SQLite). Settings come from `backend/.env`:

```
DB_NAME=university_equipment_db
DB_USER=sdrs_app
DB_PASSWORD=<your local password>
DB_HOST=127.0.0.1
DB_PORT=5433
```

Create the role/database (adjust names/port to your server):

```sql
CREATE ROLE sdrs_app WITH LOGIN PASSWORD '<password>' CREATEDB;
CREATE DATABASE university_equipment_db OWNER sdrs_app;
```

`backend/create_postgres_db.py` does the same from `.env`. On the development PC a local
cluster on port 5433 is started by `backend/start_local_postgres.ps1` (used by `start_backend.bat`
and `run_tests.bat`). `CREATEDB` is required so Django's test runner can create `test_university_equipment_db`.

## 3. Backend
```powershell
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env     # set DJANGO_SECRET_KEY and DB_PASSWORD
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py seed_demo_data
venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```
`0.0.0.0` lets a phone or emulator reach the API. Add the PC's LAN IP to `DJANGO_ALLOWED_HOSTS` in `.env`
when testing from a physical device. Run `manage.py check_overdue` from Task Scheduler/cron for periodic overdue notices.

## 4. Mobile app
```powershell
cd mobile
flutter pub get
flutter analyze
flutter test
flutter run -d chrome        # quick check against the live API
```

API base URL (`lib/config/api_config.dart`): `http://10.0.2.2:8000/api` on the Android emulator,
`http://127.0.0.1:8000/api` on web/desktop, or override with
`--dart-define=API_BASE=http://<PC-LAN-IP>:8000/api`. Android cleartext HTTP is allowed in the manifest for local development only; use HTTPS in production.

## 5. Build the Android APK
1. Install Android Studio (or command-line tools) and accept licences: `flutter doctor --android-licenses`
2. Confirm `flutter doctor` shows "Android toolchain" without errors.
3. Build (replace the IP with your server's address):
   ```powershell
   cd mobile
   flutter build apk --release --dart-define=API_BASE=http://<SERVER-IP>:8000/api
   ```
4. Output: `mobile/build/app/outputs/flutter-apk/app-release.apk`
5. Install: `adb install -r build\app\outputs\flutter-apk\app-release.apk`, or copy the file to the phone.
6. Ensure the phone and server share a network and Windows Firewall allows inbound TCP 8000.

> Status: the Android SDK is not installed on the development machine, so this APK has **not** been built or installed here. Steps above are the standard Flutter procedure and are unverified in this environment. For a distributable release, create a signing keystore and configure `android/app/build.gradle.kts` signing (the template currently signs with the debug key).

## 6. Git
```powershell
cd university-equipment-system
git init
git add .
git commit -m "Initial commit"
```
`.gitignore` excludes `backend/.env`, `venv`, uploaded media, and Flutter build output. Never commit `.env`.
