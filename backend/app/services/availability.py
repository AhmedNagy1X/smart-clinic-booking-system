from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.entities import Appointment, ClinicHour, DoctorProfile, ScheduleException, ScheduleRule

CAIRO = ZoneInfo("Africa/Cairo")


class SlotAvailabilityService:
    """S5: derives eligible slots from schedules, clinic hours and persisted blockers."""
    def available(self, db: Session, doctor_id: str, first: date, last: date) -> list[datetime]:
        doctor = db.get(DoctorProfile, doctor_id)
        if not doctor or not doctor.active or first > last:
            return []
        rules = db.query(ScheduleRule).filter_by(doctor_id=doctor_id, active=True).all()
        hours = {h.weekday: h for h in db.query(ClinicHour).all()}
        bookings = db.query(Appointment).filter(Appointment.doctor_id == doctor_id, Appointment.status == "confirmed").all()
        blocked = db.query(ScheduleException).filter(
            (ScheduleException.doctor_id == doctor_id) | (ScheduleException.clinic_wide.is_(True))
        ).all()
        occupied = {a.starts_at.astimezone(CAIRO) if a.starts_at.tzinfo else a.starts_at.replace(tzinfo=CAIRO) for a in bookings}
        result: list[datetime] = []
        now = datetime.now(CAIRO)
        day = first
        while day <= last:
            clinic = hours.get(day.weekday())
            if clinic and not clinic.closed:
                for rule in rules:
                    if rule.weekday != day.weekday():
                        continue
                    start = max(rule.start_time, clinic.open_time)
                    end = min(rule.end_time, clinic.close_time)
                    cursor = datetime.combine(day, start, CAIRO)
                    stop = datetime.combine(day, end, CAIRO)
                    step = timedelta(minutes=rule.slot_minutes)
                    while cursor + step <= stop:
                        end_slot = cursor + step
                        if cursor > now and cursor not in occupied and not any(
                            (ex.starts_at.astimezone(CAIRO) if ex.starts_at.tzinfo else ex.starts_at.replace(tzinfo=CAIRO)) < end_slot
                            and (ex.ends_at.astimezone(CAIRO) if ex.ends_at.tzinfo else ex.ends_at.replace(tzinfo=CAIRO)) > cursor
                            for ex in blocked
                        ):
                            result.append(cursor)
                        cursor += step
            day += timedelta(days=1)
        return sorted(set(result))
