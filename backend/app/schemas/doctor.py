from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class DoctorAvailabilitySlotIn(BaseModel):
    day_of_week: int
    start_time: str
    end_time: str
    slot_duration_minutes: int = 30
    is_active: bool = True


class DoctorAvailabilitySlotOut(DoctorAvailabilitySlotIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    doctor_id: str

    @field_validator("id", "doctor_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class DoctorCreate(BaseModel):
    email: EmailStr
    password: str = "Doctor@2024"
    full_name: Optional[str] = None
    specialisation: Optional[str] = None
    department: Optional[str] = None
    license_number: Optional[str] = None
    qualification: Optional[str] = None
    experience_years: int = 0
    consultation_fee: Optional[float] = 500.0
    phone: Optional[str] = None
    bio: Optional[str] = None
    is_available: bool = True
    is_active: bool = True
    availability_schedule: Optional[Dict[str, Any]] = None


class DoctorUpdate(BaseModel):
    full_name: Optional[str] = None
    specialisation: Optional[str] = None
    department: Optional[str] = None
    license_number: Optional[str] = None
    qualification: Optional[str] = None
    experience_years: Optional[int] = None
    consultation_fee: Optional[float] = None
    phone: Optional[str] = None
    bio: Optional[str] = None
    is_available: Optional[bool] = None
    is_active: Optional[bool] = None
    availability_schedule: Optional[Dict[str, Any]] = None


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    hospital_id: Optional[str] = None
    hospital_name: Optional[str] = None
    hospital_city: Optional[str] = None
    full_name: str = "Doctor"
    specialisation: Optional[str] = None
    department: Optional[str] = None
    license_number: Optional[str] = None
    qualification: Optional[str] = None
    experience_years: int = 0
    consultation_fee: Optional[float] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    availability_schedule: Optional[Dict[str, Any]] = None
    is_available: bool = True
    is_active: bool = True
    created_at: Optional[datetime] = None

    @field_validator("id", "user_id", "hospital_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class HospitalUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    description: Optional[str] = None
    departments: Optional[List[str]] = None
    facilities: Optional[List[str]] = None
    operating_hours: Optional[Dict[str, Any]] = None


class HospitalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    registration_number: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    description: Optional[str] = None
    departments: List[str] = []
    facilities: List[str] = []
    operating_hours: Dict[str, Any] = {}
    logo_url: Optional[str] = None
    is_active: bool = True
    active_doctors_count: int = 0
    total_doctors_count: int = 0

    @field_validator("id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v
