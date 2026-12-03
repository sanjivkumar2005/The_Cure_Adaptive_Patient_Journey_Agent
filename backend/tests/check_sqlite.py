import os
os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///:memory:'
os.environ['JWT_SECRET'] = 'test'
os.environ['GROQ_API_KEY'] = ''
os.environ['SUPABASE_URL'] = 'http://localhost:54321'
os.environ['SUPABASE_ANON_KEY'] = ''

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import StaticPool

engine = create_async_engine('sqlite+aiosqlite:///:memory:', connect_args={'check_same_thread': False}, poolclass=StaticPool)

async def test():
    from app.database import Base
    from app.models.users import User, PatientProfile
    from app.models.hospital import Hospital, HospitalStaff, Doctor
    from app.models.appointment import Appointment
    from app.models.symptom import Symptom, SymptomAnalysis
    from app.models.prescription import Prescription
    from app.models.medication import MedicationSchedule, MedicationAdherence
    from app.models.insurance import InsuranceCompany, InsuranceStaff, PatientInsurance, Claim, ClaimDocument
    from app.models.journey import JourneyState
    from app.models.notification import Notification
    
    async with engine.begin() as conn:
        try:
            await conn.run_sync(Base.metadata.create_all)
            print('tables created ok')
        except Exception as e:
            print(f'Error: {e}')

asyncio.run(test())
