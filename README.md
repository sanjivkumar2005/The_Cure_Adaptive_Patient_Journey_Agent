# THE CURE – Autonomous Patient Journey Agent (APJA)

A full-stack healthcare coordination platform that manages a patient's journey from symptom reporting through doctor consultation, prescription processing, medication monitoring, insurance coordination, and recovery follow-up.

## Architecture

| Component | Stack | Port |
|-----------|-------|------|
| Backend API | Python / FastAPI | 8000 |
| Hospital & Insurance Web | React / Vite / TypeScript / Tailwind | 5173 |
| Patient Mobile App | Flutter (Android) | — |
| PostgreSQL (Supabase local) | Docker | 54322 |
| Supabase Studio | — | 54323 |
| Supabase API | — | 54321 |

## Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- Flutter SDK 3.x
- Docker Desktop (running)
- Supabase CLI (`npm install -g supabase`)
- Tesseract OCR installed locally
  - Windows: `winget install UB-Mannheim.TesseractOCR`
  - Ubuntu: `sudo apt install tesseract-ocr`

## Local Setup

### 1. Clone and configure environment

```bash
cp .env.example backend/.env
# Edit backend/.env — set GROQ_API_KEY, JWT_SECRET, and TESSERACT_CMD path
```

### 2. Start Supabase local database

```bash
cd supabase-local
npx supabase start
npx supabase db reset   # applies migrations and seed data
```

Supabase outputs the local API URL and anon key — copy them into `backend/.env`.

### 3. Start the backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API available at: http://localhost:8000  
Interactive docs: http://localhost:8000/docs

### 4. Start the web application

```bash
cd hospital-insurance-web
npm install
npm run dev
```

Web app at: http://localhost:5173

### 5. Run the Flutter patient app

```bash
cd patient-app
flutter pub get
flutter run   # Android emulator must be running
```

The Android emulator reaches the backend at `http://10.0.2.2:8000`.

## Local Docker

Start the PostgreSQL database and backend API together with Docker Compose:

```bash
docker compose up -d db backend
```

The database is exposed on port 54322 (matching `DATABASE_URL` in `.env.example`), and the API is exposed on port 8000. Use `docker compose down` to stop and `docker compose down -v` to also remove the persistent `pgdata` volume.

## Running Tests

```bash
# Backend
cd backend
pytest tests/ -v --cov=app

# Flutter
cd patient-app
flutter test

# Web (TypeScript build check)
cd hospital-insurance-web
npm run build
```

## Seed Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@thecure.local | TestPass123! |
| Doctor | dr.smith@thecure.local | TestPass123! |
| Doctor | dr.jones@thecure.local | TestPass123! |
| Hospital Staff | staff1@hospital.local | TestPass123! |
| Hospital Staff | staff2@hospital.local | TestPass123! |
| Insurance Staff | staff@insure.local | TestPass123! |
| Patient | patient1@example.com | TestPass123! |
| Patient | patient2@example.com | TestPass123! |

## Project Structure

```
THE_CURE/
├── backend/                  FastAPI Python application
│   ├── app/
│   │   ├── agents/           LangGraph AI agents
│   │   ├── models/           SQLAlchemy ORM models
│   │   ├── schemas/          Pydantic schemas
│   │   ├── routers/          FastAPI route handlers
│   │   ├── services/         Business logic
│   │   ├── security/         JWT, hashing, RBAC
│   │   └── ocr/              Tesseract OCR service
│   └── tests/
├── hospital-insurance-web/   React / Vite web application
│   └── src/
│       ├── api/
│       ├── components/
│       ├── pages/
│       ├── store/
│       └── hooks/
├── patient-app/              Flutter Android application
│   └── lib/
│       ├── app/
│       ├── core/
│       └── features/
└── supabase-local/           Supabase CLI project
    └── supabase/
        ├── config.toml
        ├── migrations/
        └── seed.sql
```
