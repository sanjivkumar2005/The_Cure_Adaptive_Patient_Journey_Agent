from pydantic import BaseModel, EmailStr
from typing import Optional


class DoctorCreate(BaseModel):
    email: EmailStr
    password: str
    specialisation: Optional[str] = None
    license_number: Optional[str] = None


class DoctorUpdate(BaseModel):
    specialisation: Optional[str] = None
    license_number: Optional[str] = None
    is_available: Optional[bool] = None


class DoctorOut(BaseModel):
    id: str
    user_id: str
    hospital_id: Optional[str] = None
    specialisation: Optional[str] = None
    license_number: Optional[str] = None
    is_available: bool


class DoctorWithAccountOut(DoctorOut):
    email: Optional[str] = None
