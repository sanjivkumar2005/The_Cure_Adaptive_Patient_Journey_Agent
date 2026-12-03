# THE CURE – Setup Guide

This guide covers local setup for the backend, the hospital/insurance web
app, and the Flutter patient app, including the exact commands to install
the Flutter SDK and build the mobile app.

## Prerequisites

- Python 3.11+ (backend)
- Node.js 18+ and npm (web)
- Flutter SDK (patient app) — see below
- Tesseract OCR (optional; OCR tests skip automatically if missing)

## Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env   # then edit .env (set a strong JWT_SECRET!)
.\venv\Scripts\python -m uvicorn app.main:app --reload
```

Run the test suite with coverage:

```powershell
cd backend
.\venv\Scripts\python -m pytest --cov=app --cov-report=term
```

> The backend refuses to start when `JWT_SECRET` is unset, still at its
> placeholder value, or shorter than 32 characters.

## Hospital / Insurance web app

```powershell
cd hospital-insurance-web
npm install
npm run dev     # Vite dev server on http://localhost:5173
npm run build    # production build (type-checked)
```

## Flutter patient app

The Flutter SDK is **not** installed on this machine, so the app cannot be
built here. The source under `patient-app/` is complete and
self-consistent: every relative import resolves to an existing file and
every `package:` import is declared in `pubspec.yaml`.

### Installing the Flutter SDK (Windows)

1. Download the SDK:
   - Stable channel archive: https://docs.flutter.dev/release/archive
   - Or via Git: `git clone https://github.com/flutter/flutter.git -b stable`

2. Extract it to a path without spaces, e.g. `C:\flutter`, then add it to
   your PATH:

   ```powershell
   # per-session
   $env:Path = "C:\flutter\bin;$env:Path"
   # permanent (new terminals)
   [Environment]::SetEnvironmentVariable("Path", "C:\flutter\bin;" + $env:Path, "User")
   ```

3. Verify the install and accept the Android license (needed for APK
   builds, requires Android Studio + SDK):

   ```powershell
   flutter --version
   flutter doctor
   flutter doctor --android-licenses
   ```

### Building the patient app

```powershell
cd patient-app
flutter pub get
flutter analyze
flutter test
flutter build apk --debug      # outputs build/app/outputs/flutter-apk/
flutter build apk --release   # requires signing config for store use
```

## Supabase (local database)

```powershell
cd supabase-local
npx supabase init      # already done
npx supabase start
npx supabase db reset  # applies migrations + seed
```
