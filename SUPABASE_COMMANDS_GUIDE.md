# 🗄️ Supabase Commands - When to Run What

## ✅ YES - Only Run ONCE (First Time Setup)

### `supabase start` + `supabase db reset`

**Run these commands ONLY ONCE:**

```powershell
cd d:\THE_CURE
supabase start      # First time only
supabase db reset   # First time only (creates tables + seed data)
```

**What they do:**
- `supabase start` → Starts all Docker containers (PostgreSQL + services)
- `supabase db reset` → Creates 19 tables + adds 5 hospitals + 3 insurance companies

**After running once:**
- ✅ Supabase keeps running in Docker
- ✅ All data is saved
- ✅ Tables exist
- ✅ Seed data is there

---

## 🔄 What Happens Each Time You Restart Your Computer?

### Scenario 1: Computer Restart

**Docker Desktop should auto-start Supabase containers**

1. Restart computer
2. Docker Desktop starts automatically
3. Supabase containers resume automatically
4. ✅ Your data is still there!

**Check if running:**
```powershell
supabase status
```

**Should show:**
```
Status: RUNNING
API URL: http://localhost:54321
DB URL: postgresql://postgres:postgres@localhost:54322/postgres
...
```

**If NOT running (containers stopped):**
```powershell
supabase start  # Just this - NO db reset needed!
```

---

### Scenario 2: Docker Desktop Stops

**If Docker Desktop stops for any reason:**

```powershell
# 1. Start Docker Desktop (GUI)
# 2. Wait 60 seconds
# 3. Run:
supabase start  # Resumes containers with your data intact
```

**DON'T run `supabase db reset` again!**
- It will DELETE all your data
- It will recreate tables from scratch
- You'll lose patient registrations, appointments, etc.

---

## 📊 Command Reference

| Command | When to Use | What It Does | Run How Often |
|---------|-------------|--------------|---------------|
| `supabase start` | First time OR after containers stopped | Starts/resumes database | Once initially, then as needed |
| `supabase db reset` | ONLY first time setup | Creates tables + seed data | **ONCE ONLY** |
| `supabase status` | Anytime | Check if running | As needed |
| `supabase stop` | When you want to stop it | Stops containers | Only if you want to stop |

---

## 🎯 Real-World Usage

### First Day (Today):
```powershell
cd d:\THE_CURE

# Step 1: Start database
supabase start

# Step 2: Create tables + seed data
supabase db reset

# ✅ DONE! Never run these again (unless you want fresh data)
```

### Tomorrow (and every day after):
```powershell
# Check status first:
supabase status

# If running: ✅ Do nothing! Just start backend.
# If stopped: Run only: supabase start (NO reset!)
```

### Starting Your Project Daily:
```powershell
# 1. Check Docker Desktop is running (GUI - green whale icon)

# 2. Start backend (THIS you do every time):
cd d:\THE_CURE\backend
.\venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Start website (if needed):
cd d:\THE_CURE\hospital-insurance-web
npm run dev

# 4. Run mobile app (if needed):
cd d:\THE_CURE\patient-app
flutter run -d 10BF5T2GFZ00144
```

**Notice: NO supabase commands needed daily!**

---

## ⚠️ IMPORTANT: When to Run `supabase db reset`

### Run ONLY if you want to:
- ❌ Delete ALL your data
- ❌ Start fresh with empty database
- ❌ Reset to initial seed data (5 hospitals, 3 insurance)
- ❌ Remove all patient registrations, appointments, etc.

### This command:
1. Drops all tables
2. Recreates them from migrations
3. Adds seed data again
4. **DELETES everything you created**

**Use ONLY for:**
- Initial setup (today) ✅
- Testing/development reset 🔄
- Fixing database errors 🔧

**DON'T use for:**
- Daily startup ❌
- After computer restart ❌
- When Docker restarts ❌

---

## 🔍 How to Check Current Status

### Check if Supabase is Running:
```powershell
supabase status
```

**Output if running:**
```
Status: RUNNING
API URL: http://localhost:54321
...
```

**Output if stopped:**
```
Status: STOPPED
...
```

### Check Docker Containers:
```powershell
docker ps
```

**Should see containers like:**
- supabase_db_THE_CURE
- supabase_kong_THE_CURE
- supabase_auth_THE_CURE
- etc.

**If you see these, Supabase is running!** ✅

---

## 🎓 Summary

### ONCE (First Time - Today):
```powershell
supabase start      # Starts containers
supabase db reset   # Creates tables + seed data
```

### DAILY (Every Time You Work):
```powershell
# 1. Check: supabase status
# 2. If stopped: supabase start (NO reset!)
# 3. Start backend: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### NEVER (Unless You Want Fresh Data):
```powershell
supabase db reset   # Only if you want to delete everything
```

---

## 📌 Quick Decision Tree

**Starting your project:**
```
Is Docker Desktop running?
  └─ No → Start Docker Desktop
  └─ Yes → Continue

Run: supabase status
  └─ RUNNING → ✅ Do nothing! Start backend.
  └─ STOPPED → Run: supabase start
              Then start backend.

DON'T run: supabase db reset
```

---

## 💡 Pro Tip

**Add to your daily routine:**
```powershell
# Save this as: d:\THE_CURE\start-all.bat

@echo off
echo Checking Supabase...
cd /d %~dp0
supabase status

echo.
echo Starting Backend...
cd backend
call venv\Scripts\activate.bat
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Then just double-click `start-all.bat` daily!**

---

## ✅ Final Answer to Your Question:

> "only one time is enough for running the supabase command?"

**YES! Absolutely!**

**Run ONCE (today):**
- ✅ `supabase start`
- ✅ `supabase db reset`

**After that:**
- Supabase runs in Docker automatically
- Data persists across restarts
- Just start backend daily
- No supabase commands needed

**Only run again if:**
- Containers stopped (run `supabase start` only - NO reset!)
- You want fresh data (run `supabase db reset` - deletes everything!)

---

**Think of it like installing a program:**
- Install once ✅
- Use daily ✅
- Don't reinstall every day ❌

**Same with Supabase:**
- Setup once ✅
- Runs in background ✅
- Just use it ✅
