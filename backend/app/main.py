from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, appointments, auth, catalog, notifications, patient_records, schedules, waitlist
from app.core.config import settings

app = FastAPI(title="Smart Clinic Booking System", version="1.0.0", description="CSE251 PM1 implementation. Notification delivery uses the persisted development inbox adapter.")
app.add_middleware(CORSMiddleware, allow_origins=[settings.web_origin], allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
for router in (auth.router, catalog.router, appointments.router, schedules.router, waitlist.router, patient_records.router, notifications.router, admin.router):
    app.include_router(router)


@app.get("/health", tags=["Operations"])
def health():
    from sqlalchemy import text
    from app.db.session import engine
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
