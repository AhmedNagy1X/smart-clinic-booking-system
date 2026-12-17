from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.entities import ClinicHour, DoctorProfile, ScheduleRule, User


class ScheduleService:
    """S4: recurring schedules, clinic hours and exception validation."""
    @staticmethod
    def validate_period(db: Session, doctor_id: str, weekday: int, start, end, ignore_id: str | None = None) -> None:
        if end <= start:
            raise HTTPException(422, "Schedule end must be later than its start")
        query = db.query(ScheduleRule).filter(ScheduleRule.doctor_id == doctor_id, ScheduleRule.weekday == weekday, ScheduleRule.active.is_(True), ScheduleRule.start_time < end, ScheduleRule.end_time > start)
        if ignore_id:
            query = query.filter(ScheduleRule.id != ignore_id)
        if query.first():
            raise HTTPException(409, "Schedule period overlaps an existing period")

    @staticmethod
    def replace_hours(db: Session, weekday: int, start, end, closed: bool) -> ClinicHour:
        if not closed and end <= start:
            raise HTTPException(422, "Closing time must be later than opening time")
        row = db.query(ClinicHour).filter_by(weekday=weekday).one_or_none()
        if not row:
            row = ClinicHour(weekday=weekday, open_time=start, close_time=end, closed=closed)
            db.add(row)
        else:
            row.open_time, row.close_time, row.closed = start, end, closed
        return row
