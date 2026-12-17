from datetime import date, datetime
from typing import Protocol


class IBookingAccess(Protocol):
    """Patient-facing system boundary for account, catalog, slots and appointments."""
    def book(self, patient_id: str, doctor_id: str, slot: datetime): ...


class IWaitlistAccess(Protocol):
    """Patient-facing system boundary for entries, offers and responses."""
    def enroll(self, patient_id: str, doctor_id: str, first: date, last: date): ...


class IDoctorOperations(Protocol):
    """Doctor-facing boundary for schedules, assigned appointments and history."""
    def assigned_appointments(self, doctor_id: str, day: date): ...


class IClinicAdministration(Protocol):
    """Staff/admin boundary for schedules and clinic configuration."""
    def update_clinic_hours(self, weekday: int, opens, closes): ...


class INotificationGateway(Protocol):
    """Required provider contract; local implementation writes an in-app result."""
    def deliver(self, user_id: str, kind: str, title: str, body: str): ...


class IIdentity(Protocol):
    def authenticate(self, email: str, password: str): ...


class IPatientRecord(Protocol):
    def history_for(self, patient_id: str, actor_id: str): ...


class IDoctorCatalog(Protocol):
    def search(self, query: str | None, specialty_id: str | None): ...


class ISchedule(Protocol):
    def exceptions(self, starts: datetime, ends: datetime): ...


class ISlotAvailability(Protocol):
    def available(self, doctor_id: str, first: date, last: date): ...


class IAppointment(Protocol):
    def book(self, patient_id: str, doctor_id: str, starts_at: datetime): ...


class IPreferences(Protocol):
    def get_for(self, user_id: str): ...


class INotificationDelivery(Protocol):
    def deliver(self, user_id: str, kind: str, title: str, body: str): ...


class IUserAdmin(Protocol):
    def create_staff(self, email: str, role: str, full_name: str): ...


class IClinicInformation(Protocol):
    def get(self): ...


class IClinicReporting(Protocol):
    def report(self, start: date, end: date): ...


class IAudit(Protocol):
    def record(self, actor_id: str, event: str, record_type: str, record_id: str): ...


class IWaitlist(Protocol):
    def enroll(self, patient_id: str, doctor_id: str, date_from: date, date_to: date): ...
