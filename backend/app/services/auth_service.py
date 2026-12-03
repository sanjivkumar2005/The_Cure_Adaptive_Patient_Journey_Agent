import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import User, PatientProfile
from app.models.hospital import HospitalStaff
from app.models.insurance import InsuranceStaff
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.security.hashing import hash_password, verify_password
from app.security.jwt import create_access_token
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

VALID_ROLES = {"patient", "hospital_staff", "insurance_staff", "doctor", "admin"}


async def register(db: AsyncSession, req: RegisterRequest) -> User:
    if req.role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{req.role}'. Choose from: {', '.join(sorted(VALID_ROLES))}",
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
        staff = HospitalStaff(user_id=user.id)
        db.add(staff)
    elif req.role == "insurance_staff":
        staff = InsuranceStaff(user_id=user.id)
        db.add(staff)

    await db.commit()
    await db.refresh(user)
    return user


async def login(db: AsyncSession, req: LoginRequest) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": user.id, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        user_id=user.id,
    )
