# Switch from Local to Cloud Supabase

## Steps to use Supabase Cloud:

### 1. Create Cloud Project
1. Go to https://supabase.com
2. Sign up / Log in
3. Click "New Project"
4. Fill in:
   - Name: THE_CURE
   - Database Password: (choose a strong password - SAVE THIS!)
   - Region: Choose closest to you
5. Wait 2-3 minutes for project to be created

### 2. Get Connection Details
1. In your Supabase project dashboard, go to **Settings** → **Database**
2. Copy these values:
   - **Connection String** (Pooler mode recommended for serverless)
   - Or individual values:
     - Host
     - Database name
     - Port
     - User
     - Password

3. Go to **Settings** → **API**
4. Copy:
   - **Project URL**
   - **anon/public key**
   - **service_role key** (keep this secret!)

### 3. Update backend/.env
Replace the DATABASE_URL and SUPABASE values:

```env
# OLD (local):
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:54322/postgres
SUPABASE_URL=http://localhost:54321
SUPABASE_ANON_KEY=eyJhbGci...

# NEW (cloud):
DATABASE_URL=postgresql+asyncpg://postgres.[YOUR-PROJECT-REF]:[YOUR-PASSWORD]@aws-0-ap-south-1.pooler.supabase.com:6543/postgres
SUPABASE_URL=https://[YOUR-PROJECT-REF].supabase.co
SUPABASE_ANON_KEY=[YOUR-ANON-KEY-FROM-DASHBOARD]
SUPABASE_SERVICE_KEY=[YOUR-SERVICE-ROLE-KEY]
```

### 4. Apply Database Schema to Cloud
Since your cloud database is empty, run:

```bash
# Stop local Supabase first
supabase stop

# Link to your cloud project
supabase link --project-ref YOUR_PROJECT_REF

# Push your migrations to cloud
supabase db push

# Or manually run the migration SQL in Supabase dashboard SQL editor:
# - Copy content of d:\THE_CURE\supabase\migrations\20240101000000_initial_schema.sql
# - Paste in Supabase Dashboard → SQL Editor → New Query
# - Run it

# Then run seed data:
# - Copy content of d:\THE_CURE\supabase\seed.sql
# - Paste in SQL Editor
# - Run it
```

### 5. Update Mobile App Config
If using cloud, update patient-app to use cloud URL instead of your computer's IP.

### 6. Restart Backend
```bash
# Backend will now connect to cloud database
cd d:\THE_CURE\backend
.\venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Verification
- Login should work with same credentials
- All 5 hospitals and 3 insurance companies should be there
- Mobile app can register patients

## To Switch Back to Local
Just change backend/.env back to local values and run `supabase start`

## Cost Considerations
- **Free tier**: 500MB database, 2GB bandwidth/month, 50MB file storage
- **Pro tier**: $25/month - 8GB database, 250GB bandwidth, 100GB storage
- For final year project, free tier should be enough
- Database pauses after 1 week of inactivity (free tier) - just visit dashboard to wake it up
