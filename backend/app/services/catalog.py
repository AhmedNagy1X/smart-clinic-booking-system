from sqlalchemy.orm import Session

from app.models.entities import DoctorProfile, Specialty, User


class DoctorCatalogService:
    """S3: active doctor and specialty catalog queries."""
    @staticmethod
    def search(db: Session, query: str | None = None, specialty_id: str | None = None) -> list[dict]:
        rows = db.query(DoctorProfile).join(User).join(Specialty).filter(DoctorProfile.active.is_(True), Specialty.active.is_(True))
        if query:
            rows = rows.filter(User.full_name.ilike(f"%{query.strip()}%"))
        if specialty_id:
            rows = rows.filter(DoctorProfile.specialty_id == specialty_id)
        return [{"id": d.id, "name": d.user.full_name, "specialty": d.specialty.name, "specialty_id": d.specialty_id, "bio": d.bio, "room": d.room} for d in rows.order_by(User.full_name).all()]
