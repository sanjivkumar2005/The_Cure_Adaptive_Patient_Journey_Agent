import logging
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import User, PatientProfile
from app.models.hospital import Hospital, HospitalStaff, Doctor
from app.models.insurance import InsuranceCompany, InsuranceStaff
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserOut
from app.security.hashing import hash_password, verify_password
from app.security.jwt import create_access_token
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

VALID_ROLES = {"patient", "hospital_staff", "insurance_staff", "doctor", "admin"}
_ORG_REQUIRED_ROLES = {"hospital_staff", "insurance_staff", "doctor"}


async def _resolve_or_create_hospital(db: AsyncSession, req: RegisterRequest) -> Hospital:
    result = await db.execute(
        select(Hospital).where(Hospital.registration_number == req.registration_number)
    )
    hospital = result.scalar_one_or_none()
    if hospital:
        return hospital

    result = await db.execute(
        select(Hospital).where(Hospital.name == req.organization_name)
    )
    hospital = result.scalar_one_or_none()
    if hospital:
        return hospital

    hospital = Hospital(
        name=req.organization_name,
        registration_number=req.registration_number,
        address=req.address,
        city=req.city,
        phone=req.phone,
        email=req.contact_email or req.email,
        is_active=True,
    )
    db.add(hospital)
    await db.flush()
    return hospital


async def _resolve_or_create_insurance_company(
    db: AsyncSession, req: RegisterRequest
) -> InsuranceCompany:
    result = await db.execute(
        select(InsuranceCompany).where(
            InsuranceCompany.registration_number == req.registration_number
        )
    )
    company = result.scalar_one_or_none()
    if company:
        return company

    result = await db.execute(
        select(InsuranceCompany).where(InsuranceCompany.name == req.organization_name)
    )
    company = result.scalar_one_or_none()
    if company:
        return company

    company = InsuranceCompany(
        name=req.organization_name,
        registration_number=req.registration_number,
        contact_email=req.contact_email or req.email,
        contact_phone=req.contact_phone or req.phone,
        address=req.address,
        is_active=True,
    )
    db.add(company)
    await db.flush()
    return company


async def register(db: AsyncSession, req: RegisterRequest) -> User:
    if req.role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{req.role}'. Choose from: {', '.join(sorted(VALID_ROLES))}",
        )

    if req.role in _ORG_REQUIRED_ROLES:
        if not req.organization_name or not req.registration_number:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization name and registration number are required for staff registration",
            )

    existing = await db.execute(select(User).where(User.email == req.email.lower().strip()))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    clean_email = req.email.lower().strip()
    user = User(
        email=clean_email,
        password_hash=hash_password(req.password),
        role=req.role,
    )
    db.add(user)
    await db.flush()

    if req.role == "patient":
        fallback_name = req.full_name or clean_email.split("@")[0].replace(".", " ").title()
        norm_gender = req.gender.strip().lower() if req.gender else None
        if norm_gender not in (None, "male", "female", "other"):
            norm_gender = "other"
        pat_num = f"PAT-{str(uuid.uuid4())[:8].upper()}"
        profile = PatientProfile(
            user_id=user.id,
            patient_number=pat_num,
            full_name=fallback_name,
            date_of_birth=req.date_of_birth,
            phone=req.phone,
            gender=norm_gender,
            preferred_language=req.preferred_language or "en",
        )
        db.add(profile)
    elif req.role == "hospital_staff":
        hospital = await _resolve_or_create_hospital(db, req)
        staff = HospitalStaff(
            user_id=user.id,
            hospital_id=hospital.id,
            full_name=req.full_name,
            job_title=req.job_title or "Hospital Administrator",
            department="Administration",
        )
        db.add(staff)
    elif req.role == "insurance_staff":
        company = await _resolve_or_create_insurance_company(db, req)
        staff = InsuranceStaff(
            user_id=user.id,
            company_id=company.id,
            full_name=req.full_name,
            job_title=req.job_title or "Insurance Claims Analyst",
            department="Claims",
        )
        db.add(staff)
    elif req.role == "doctor":
        hospital = await _resolve_or_create_hospital(db, req)
        doctor = Doctor(
            user_id=user.id,
            hospital_id=hospital.id,
            full_name=req.full_name or clean_email.split("@")[0].title(),
            specialisation=req.specialisation or "General Medicine",
            license_number=req.license_number,
            email=clean_email,
        )
        db.add(doctor)

    await db.commit()
    await db.refresh(user)
    return user


async def build_user_out(db: AsyncSession, user: User) -> UserOut:
    full_name: str | None = None
    job_title: str | None = None
    organization_id: str | None = None
    organization_name: str | None = None

    if user.role == "patient":
        result = await db.execute(
            select(PatientProfile).where(PatientProfile.user_id == user.id)
        )
        profile = result.scalar_one_or_none()
        if profile:
            full_name = profile.full_name

    elif user.role == "hospital_staff":
        result = await db.execute(
            select(HospitalStaff, Hospital)
            .join(Hospital, Hospital.id == HospitalStaff.hospital_id, isouter=True)
            .where(HospitalStaff.user_id == user.id)
        )
        row = result.first()
        if row:
            staff, hospital = row
            full_name = staff.full_name or user.email.split("@")[0].title()
            job_title = staff.job_title
            if hospital:
                organization_id = str(hospital.id)
                organization_name = hospital.name

    elif user.role == "insurance_staff":
        result = await db.execute(
            select(InsuranceStaff, InsuranceCompany)
            .join(
                InsuranceCompany,
                InsuranceCompany.id == InsuranceStaff.company_id,
                isouter=True,
            )
            .where(InsuranceStaff.user_id == user.id)
        )
        row = result.first()
        if row:
            staff, company = row
            full_name = staff.full_name or user.email.split("@")[0].title()
            job_title = staff.job_title
            if company:
                organization_id = str(company.id)
                organization_name = company.name

    elif user.role == "doctor":
        result = await db.execute(
            select(Doctor, Hospital)
            .join(Hospital, Hospital.id == Doctor.hospital_id, isouter=True)
            .where(Doctor.user_id == user.id)
        )
        row = result.first()
        if row:
            doctor, hospital = row
            full_name = doctor.full_name
            if hospital:
                organization_id = str(hospital.id)
                organization_name = hospital.name

    return UserOut(
        id=str(user.id),
        email=user.email,
        role=user.role,
        full_name=full_name,
        job_title=job_title,
        organization_id=organization_id,
        organization_name=organization_name,
    )


async def login(db: AsyncSession, req: LoginRequest) -> TokenResponse:
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated",
        )

    token = create_access_token({"sub": str(user.id), "role": user.role})
    user_out = await build_user_out(db, user)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        user_id=str(user.id),
        user=user_out,
    )


async def reset_password(db: AsyncSession, email: str, new_password: str | None) -> dict:
    clean_email = email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with that email address",
        )
    if new_password:
        if len(new_password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be at least 8 characters",
            )
        user.password_hash = hash_password(new_password)
        await db.commit()
        return {"message": "Password updated successfully. You can now sign in."}
    return {"message": "Account verified. Enter your new password to complete reset."}
