from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.security.jwt import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    payload = decode_token(token)
    user_id: str = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    # Import here to avoid circular imports
    from app.models.users import User

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


@dataclass
class HospitalContext:
    hospital_id: str
    role: str


@dataclass
class InsuranceContext:
    company_id: str
    role: str


async def resolve_hospital_context(
    db: AsyncSession, current_user
) -> HospitalContext | None:
    """
    Resolve the caller's hospital_id from their staff/doctor row,
    or None when there is no linkage. The hospital_id is NEVER taken
    from request parameters.
    """
    from app.models.hospital import HospitalStaff, Doctor

    if current_user.role == "hospital_staff":
        result = await db.execute(
            select(HospitalStaff).where(HospitalStaff.user_id == current_user.id)
        )
        staff = result.scalar_one_or_none()
        if not staff or not staff.hospital_id:
            return None
        return HospitalContext(hospital_id=staff.hospital_id, role=current_user.role)

    if current_user.role == "doctor":
        result = await db.execute(
            select(Doctor).where(Doctor.user_id == current_user.id)
        )
        doctor = result.scalar_one_or_none()
        if not doctor or not doctor.hospital_id:
            return None
        return HospitalContext(hospital_id=doctor.hospital_id, role=current_user.role)

    return None


async def require_hospital_context(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> HospitalContext:
    """
    Hospital-scoped route dependency: resolves the caller's hospital from
    their HospitalStaff/Doctor row and fails closed with 403 when absent.
    """
    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )
    return ctx


async def resolve_insurance_context(
    db: AsyncSession, current_user
) -> InsuranceContext | None:
    """
    Resolve the caller's company_id from their InsuranceStaff row,
    or None when the row/company_id is missing. Never de-scopes.
    """
    from app.models.insurance import InsuranceStaff

    if current_user.role != "insurance_staff":
        return None

    result = await db.execute(
        select(InsuranceStaff).where(InsuranceStaff.user_id == current_user.id)
    )
    staff = result.scalar_one_or_none()
    if not staff or not staff.company_id:
        return None
    return InsuranceContext(company_id=staff.company_id, role=current_user.role)


async def require_insurance_context(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InsuranceContext:
    """
    Insurance-scoped route dependency: resolves the caller's company from
    their InsuranceStaff row and fails closed with 403 when absent.
    """
    ctx = await resolve_insurance_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No insurance company linkage for this account",
        )
    return ctx
