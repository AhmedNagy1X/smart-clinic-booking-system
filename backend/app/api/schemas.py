from datetime import date, datetime, time

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(min_length=6, max_length=40)
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    phone: str | None = Field(default=None, max_length=40)


class BookingIn(BaseModel):
    doctor_id: str
    starts_at: datetime


class RescheduleIn(BaseModel):
    starts_at: datetime


class CancelIn(BaseModel):
    reason: str | None = Field(default=None, max_length=300)


class ScheduleRuleIn(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    slot_minutes: int = Field(default=30, ge=10, le=120)


class ExceptionIn(BaseModel):
    starts_at: datetime
    ends_at: datetime
    reason: str = Field(min_length=2, max_length=240)
    doctor_id: str | None = None
    clinic_wide: bool = False


class HoursIn(BaseModel):
    weekday: int = Field(ge=0, le=6)
    open_time: time
    close_time: time
    closed: bool = False


class DoctorIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = ""
    specialty_id: str
    bio: str = ""
    room: str = ""
    password: str = Field(min_length=10)


class WaitlistIn(BaseModel):
    doctor_id: str
    date_from: date
    date_to: date
    time_from: time | None = None
    time_to: time | None = None


class PolicyIn(BaseModel):
    expiry_minutes: int = Field(ge=15, le=1440)
    earliest_match: bool = True


class StaffIn(BaseModel):
    full_name: str
    email: EmailStr
    phone: str = ""
    role: str = Field(pattern="^(doctor|clinic_staff|clinic_admin)$")
    password: str = Field(min_length=10)
