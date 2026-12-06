from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.auth import ForgotPasswordRequest, LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.register(db, req)
    login_req = LoginRequest(email=req.email, password=req.password)
    return await auth_service.login(db, login_req)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await auth_service.login(db, req)


@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    return await auth_service.reset_password(db, req.email, req.new_password)


@router.get("/me", response_model=UserOut)
async def me(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await auth_service.build_user_out(db, current_user)
