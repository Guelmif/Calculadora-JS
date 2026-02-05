import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.notification import Notification
from app.models.user import User
from app.services.google_calendar import GoogleCalendarService
from app.services.sms import get_sms_provider

logger = logging.getLogger(__name__)


class NotifierService:
    def __init__(self, db: Session, settings: Settings):
        self.db = db
        self.settings = settings
        self.calendar = GoogleCalendarService(settings)
        self.sms = get_sms_provider(settings)

    def run(self, lead_minutes: int | None = None, tolerance_minutes: int | None = None) -> dict:
        lead = lead_minutes or self.settings.default_lead_minutes
        tolerance = tolerance_minutes or self.settings.tolerance_minutes

        events = self.calendar.events_in_window(lead, tolerance)
        users = self._active_users_by_email()

        notified_users = 0
        skipped_duplicates = 0

        for event in events:
            event_id = event.get("id")
            attendees = event.get("attendees", [])
            title = event.get("summary", "Sem título")
            starts_at = self.calendar.extract_start(event).astimezone(ZoneInfo(self.settings.timezone))

            for attendee in attendees:
                email = attendee.get("email", "").lower()
                user = users.get(email)
                if not user:
                    continue

                if self._already_sent(event_id, user.id, lead):
                    skipped_duplicates += 1
                    logger.info(
                        "notification_skipped_duplicate",
                        extra={"event_id": event_id, "user_id": user.id, "lead_minutes": lead},
                    )
                    continue

                message = self._build_message(title, starts_at, lead)
                self.sms.send(user.phone_e164, message)
                self._register_sent(event_id, user.id, lead)
                notified_users += 1
                logger.info(
                    "notification_sent",
                    extra={"event_id": event_id, "user_id": user.id, "phone": user.phone_e164},
                )

        return {
            "processed_events": len(events),
            "notified_users": notified_users,
            "skipped_duplicates": skipped_duplicates,
        }

    def _active_users_by_email(self) -> dict[str, User]:
        query = select(User).where(User.is_active.is_(True))
        rows = self.db.execute(query).scalars().all()
        return {u.email.lower(): u for u in rows}

    def _already_sent(self, event_id: str, user_id: int, lead_minutes: int) -> bool:
        query = select(Notification.id).where(
            Notification.google_event_id == event_id,
            Notification.user_id == user_id,
            Notification.lead_minutes == lead_minutes,
            Notification.status == "SENT",
        )
        return self.db.execute(query).first() is not None

    def _register_sent(self, event_id: str, user_id: int, lead_minutes: int) -> None:
        row = Notification(
            google_event_id=event_id,
            user_id=user_id,
            lead_minutes=lead_minutes,
            status="SENT",
            sent_at=datetime.utcnow(),
        )
        self.db.add(row)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()

    @staticmethod
    def _build_message(title: str, starts_at: datetime, lead_minutes: int) -> str:
        starts_fmt = starts_at.strftime("%d/%m/%Y %H:%M")
        return f"Lembrete: '{title}' começa às {starts_fmt} (em {lead_minutes} min)."
