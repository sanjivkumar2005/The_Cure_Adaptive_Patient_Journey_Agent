# THE CURE - Complete Project Run Guide

## 📱 Your Phone Connected
- Device: **I2405 (Android 16)**
- Device ID: `10BF5T2GFZ00144`
- Status: ✅ Ready to run Flutter app

---

## 🚀 Step-by-Step Guide (Follow in Order)

### STEP 1: Start the Database (Supabase)

Open **Terminal 1** (PowerShell):

```powershell
# Navigate to project
cd d:\THE_CURE

# Start Supabase (this will start PostgreSQL in Docker)
supabase start

# Apply database schema and seed data (5 hospitals + 3 insurance companies)
supabase db reset
```

**Expected Output:**
```
Started supabase local development setup.
API URL: http://localhost:54321
...
Database reset successful
```

**Important URLs:**
- Supabase Studio: http://localhost:54323
- Database URL: postgresql://postgres:postgres@localhost:54322/postgres

---

### STEP 2: Configure Backend Environment

```powershell
# Navigate to backend
cd d:\THE_CURE\backend

# Copy environment template
copy .env.example .env

# Open .env file in notepad
notepad .env
```

**Edit the .env file:**
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:54322/postgres
SUPABASE_URL=http://localhost:54321
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImV4cCI6MTk4MzgxMjk5Nn0.EGIM96RAZx35lJzdJsyH-qQwv8Hdp7fsn3W0YpN81IU

JWT_SECRET_KEY=your-super-secret-jwt-key-min-32-characters-long-change-this
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

# Get free API key from: https://console.groq.com/
GROQ_API_KEY=your-groq-api-key-here

# Tesseract (optional - leave as is if not installed)
TESSERACT_CMD=/usr/bin/tesseract
UPLOAD_DIR=./uploads
MAX_FILE_SIZE_MB=10
ALLOWED_IMAGE_TYPES=image/png,image/jpeg,image/jpg,image/tiff
ALLOWED_PDF_TYPES=application/pdf
```

**📝 Important:** 
- If you don't have GROQ_API_KEY, get one free at: https://console.groq.com/
- Change the JWT_SECRET_KEY to something secure

**Save and close** the file.

---

### STEP 3: Start the Backend (FastAPI)

In **Terminal 2** (keep Terminal 1 running):

```powershell
# Navigate to backend
cd d:\THE_CURE\backend

# Create virtual environment (only needed first time)
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies (only needed first time or when requirements change)
pip install -r requirements.txt

# Start the backend server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Expected Output:**
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Test it:** Open browser → http://localhost:8000/health
Should show: `{"status":"ok"}`

**API Documentation:** http://localhost:8000/docs

---

### STEP 4: Start the Hospital/Insurance Website

In **Terminal 3** (keep Terminals 1 & 2 running):

```powershell
# Navigate to website
cd d:\THE_CURE\hospital-insurance-web

# Install dependencies (only needed first time)
npm install

# Start development server
npm run dev
```

**Expected Output:**
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: http://192.168.x.x:5173/
  ➜  press h + enter to show help
```

**Test it:** Open browser → http://localhost:5173
You should see the login page.

---

### STEP 5: Configure Flutter App for Your Network

```powershell
# Open the Flutter constants file
notepad d:\THE_CURE\patient-app\lib\core\constants\app_constants.dart
```

**Find this line:**
```dart
static const String kApiBaseUrl = 'http://10.0.2.2:8000';
```

**Change it to your computer's local IP:**
```dart
static const String kApiBaseUrl = 'http://192.168.x.x:8000';
```

**How to find your IP:**
```powershell
ipconfig
# Look for "IPv4 Address" under your active network adapter
# Example: 192.168.1.100
```

Replace `192.168.x.x` with your actual IP address.

**Save and close** the file.

**Why this change?**
- `10.0.2.2` works for Android emulator
- Your physical phone needs your computer's actual IP address
- Both devices must be on the same WiFi network

---

### STEP 6: Run Flutter App on Your Phone

In **Terminal 4**:

```powershell
# Navigate to Flutter app
cd d:\THE_CURE\patient-app

# Verify phone is connected
flutter devices
# Should show: I2405 (mobile) • 10BF5T2GFZ00144 • android-arm64

# Clean previous builds (recommended)
flutter clean

# Get dependencies
flutter pub get

# Run on your phone (this will build and install)
flutter run -d 10BF5T2GFZ00144
```

**Expected Process:**
1. Building APK... (2-5 minutes first time)
2. Installing on device...
3. Launching app...
4. App appears on your phone!

**Alternative (if device ID doesn't work):**
```powershell
flutter run
# It will show a list, type the number for your phone
```

---

## 🔐 Test Accounts

### On Website (http://localhost:5173)

**Hospital Staff Login:**
| Email | Password | Hospital |
|-------|----------|----------|
| eastcoast@thecure.dev | EastCoast@2024 | East Coast Hospital |
| citycare@thecure.dev | CityCare@2024 | City Care Hospital |
| manakula@thecure.dev | Manakula@2024 | Manakula Vinayagar MC |

**Insurance Staff Login:**
| Email | Password | Company |
|-------|----------|---------|
| lifeshield@thecure.dev | LifeShield@2024 | LifeShield Insurance |
| medcover@thecure.dev | MedCover@2024 | MedCover India |

### On Mobile App

**Register a New Patient:**
- Open the app on your phone
- Click "Register"
- Fill in your details
- Login with your credentials

---

## ✅ Verification Checklist

After starting everything, verify:

- [ ] Terminal 1: Supabase running (green status)
- [ ] Terminal 2: Backend running on port 8000
- [ ] Terminal 3: Website running on port 5173
- [ ] Terminal 4: Flutter app running on phone
- [ ] Browser: http://localhost:8000/health shows `{"status":"ok"}`
- [ ] Browser: http://localhost:5173 shows login page
- [ ] Phone: THE CURE app opened and shows splash/login screen

---

## 🔧 Common Issues & Solutions

### Issue 1: "Connection refused" on phone app

**Solution:**
```powershell
# Check if Windows Firewall is blocking port 8000
# Allow inbound connections on port 8000

# Or temporarily disable firewall for testing
```

**Better solution:**
```powershell
# Make sure phone and computer are on SAME WiFi network
# Use your computer's actual IP in app_constants.dart
ipconfig  # Find your IPv4 Address
```

### Issue 2: Supabase won't start

**Solution:**
```powershell
# Check if Docker is running
docker ps

# If not, start Docker Desktop
# Then try: supabase start
```

### Issue 3: Flutter build fails

**Solution:**
```powershell
# Clean and rebuild
cd d:\THE_CURE\patient-app
flutter clean
flutter pub get
flutter run
```

### Issue 4: Backend won't start

**Solution:**
```powershell
# Make sure venv is activated (you should see (venv) in prompt)
.\venv\Scripts\activate

# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Check if port 8000 is free
netstat -ano | findstr :8000
```

### Issue 5: "GROQ_API_KEY" error in backend

**Solution:**
1. Get free API key: https://console.groq.com/
2. Sign up (free)
3. Create API key
4. Add to backend/.env file:
   ```
   GROQ_API_KEY=gsk_your_actual_key_here
   ```
5. Restart backend server

---

## 📱 Testing the App

### On Mobile App:
1. **Register as Patient**
2. **Report Symptoms** (try voice input in Tamil/English)
3. **Browse Hospitals & Doctors**
4. **Book Appointment**
5. **Upload Prescription** (take photo)
6. **View Medication Schedule**
7. **Check Journey Tracker**

### On Website:
1. **Login as Hospital** (eastcoast@thecure.dev)
2. **View Dashboard**
3. **Manage Doctors**
4. **View Appointments**
5. **Submit Insurance Requests**

---

## 🛑 Stopping Everything

When done testing:

```powershell
# Terminal 4 (Flutter): Press 'q' to quit
# Or press Ctrl+C

# Terminal 3 (Website): Ctrl+C

# Terminal 2 (Backend): Ctrl+C

# Terminal 1 (Supabase):
supabase stop

# Or to stop and remove all data:
supabase stop --no-backup
```

---

## 📊 Expected Performance

- **Backend startup:** ~2-3 seconds
- **Website startup:** ~5-10 seconds
- **Flutter first build:** ~3-5 minutes
- **Flutter hot reload:** ~1-2 seconds
- **API response time:** <100ms

---

## 🎯 Success Indicators

You'll know everything works when:

✅ You can login to the website (http://localhost:5173)
✅ The website shows hospital dashboard with statistics
✅ The mobile app opens on your phone
✅ You can register a new patient on mobile
✅ You can report symptoms (AI analyzes them)
✅ You can browse hospitals and doctors
✅ The backend logs show API requests

---

## 📞 Quick Reference

| Service | URL/Command | Status Check |
|---------|-------------|--------------|
| Database | http://localhost:54323 | Supabase Studio |
| Backend API | http://localhost:8000 | /health endpoint |
| API Docs | http://localhost:8000/docs | Interactive docs |
| Website | http://localhost:5173 | Login page |
| Mobile App | On Phone | THE CURE icon |

---

## 🎉 You're All Set!

Follow these steps in order, and your complete healthcare platform will be running:
- ✅ Database with 5 hospitals + 3 insurance providers
- ✅ Backend with 6 AI agents
- ✅ Hospital & Insurance website
- ✅ Patient mobile app on your phone

**Need help?** Check the error messages and refer to Common Issues section above.
