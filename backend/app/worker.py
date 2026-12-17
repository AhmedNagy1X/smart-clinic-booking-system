import logging
import time

from app.db.session import SessionLocal
from app.services.notifications import NotificationScheduler
from app.services.waitlist import WaitlistService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("clinic-worker")


def run_once() -> tuple[int, int]:
    with SessionLocal() as db:
        expired = WaitlistService.expire_due(db)
        reminders = NotificationScheduler().deliver_due(db)
        return expired, reminders


if __name__ == "__main__":
    while True:
        try:
            expired, reminders = run_once()
            if expired or reminders:
                logger.info("Processed %s expired offers and %s reminders", expired, reminders)
        except Exception:
            logger.exception("Background notification/waitlist cycle failed")
        time.sleep(60)
