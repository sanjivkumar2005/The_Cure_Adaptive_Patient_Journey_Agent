import logging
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

# Roles that require an organization
_ORG_REQUIRED_ROLES = {"hospital_staff", "insurance_staff", "doctor"}


async def _resolve_or_create_hospital(db: AsyncSession, req: RegisterRequest) -> Hospital:
    """Return an existing Hospital (match on registration_number, then name) or create one."""
    # 1. Match on registration_number
    result = await db.execute(
        select(Hospital).where(Hospital.registration_number == req.registration_number)
    )
    hospital = result.scalar_one_or_none()
    if hospital:
        return hospital

    # 2. Match on exact name
    result = await db.execute(
        select(Hospital).where(Hospital.name == req.organization_name)
    )
    hospital = result.scalar_one_or_none()
    if hospital:
        return hospital

    # 3. Create
    hospital = Hospital(
        name=req.organization_name,
        registration_number=req.registration_number,
        address=req.address,
        phone=req.phone,
    )
    db.add(hospital)
    await db.flush()
    return hospital


async def _resolve_or_create_insurance_company(
    db: AsyncSession, req: RegisterRequest
) -> InsuranceCompany:
    """Return an existing InsuranceCompany or create one."""
    # 1. Match on registration_number
    result = await db.execute(
        select(InsuranceCompany).where(
            InsuranceCompany.registration_number == req.registration_number
        )
    )
    company = result.scalar_one_or_none()
    if company:
        return company

    # 2. Match on exact name
    result = await db.execute(
        select(InsuranceCompany).where(InsuranceCompany.name == req.organization_name)
    )
    company = result.scalar_one_or_none()
    if company:
        return company

    # 3. Create
    company = InsuranceCompany(
        name=req.organization_name,
        registration_number=req.registration_number,
        contact_email=req.contact_email,
        contact_phone=req.contact_phone,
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

    # Reject staff/doctor registrations that omit org fields
    if req.role in _ORG_REQUIRED_ROLES:
        if not req.organization_name or not req.registration_number:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization name and registration number are required for staff registration",
            )

    existing = await db.execute(select(User).where(User.email == req.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=req.email,
        password_hash=hash_password(req.password),
        role=req.role,
    )
    db.add(user)
    await db.flush()  # get user.id before creating profile

    if req.role == "patient":
        profile = PatientProfile(
            user_id=user.id,
            full_name=req.full_name,
        )
        db.add(profile)
    elif req.role == "hospital_staff":
        hospital = await _resolve_or_create_hospital(db, req)
        staff = HospitalStaff(
            user_id=user.id,
            hospital_id=hospital.id,
            job_title=req.job_title,
        )
        db.add(staff)
    elif req.role == "insurance_staff":
        company = await _resolve_or_create_insurance_company(db, req)
        staff = InsuranceStaff(
            user_id=user.id,
            company_id=company.id,
            job_title=req.job_title,
        )
        db.add(staff)
    elif req.role == "doctor":
        hospital = await _resolve_or_create_hospital(db, req)
        doctor = Doctor(
            user_id=user.id,
            hospital_id=hospital.id,
            specialisation=req.specialisation,
            license_number=req.license_number,
        )
        db.add(doctor)

    await db.commit()
    await db.refresh(user)
    return user


async def build_user_out(db: AsyncSession, user: User) -> UserOut:
    """Build an enriched UserOut with org id/name and full_name."""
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
            job_title = staff.job_title
            if hospital:
                organization_id = hospital.id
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
            job_title = staff.job_title
            if company:
                organization_id = company.id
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
            if hospital:
                organization_id = hospital.id
                organization_name = hospital.name

    return UserOut(
        id=user.id,
        email=user.email,
        role=user.role,
        full_name=full_name,
        job_title=job_title,
        organization_id=organization_id,
        organization_name=organization_name,
    )


async def login(db: AsyncSession, req: LoginRequest) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": user.id, "role": user.role})
    user_out = await build_user_out(db, user)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        user_id=user.id,
        user=user_out,
    )
