from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dateutil import parser
from google.oauth2 import service_account
from googleapiclient.discovery import build

from app.core.config import Settings

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


class GoogleCalendarService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _client(self):
        credentials = service_account.Credentials.from_service_account_file(
            self.settings.google_service_account_file,
            scopes=SCOPES,
        )
        return build("calendar", "v3", credentials=credentials, cache_discovery=False)

    def events_in_window(self, lead_minutes: int, tolerance_minutes: int) -> list[dict]:
        tz = ZoneInfo(self.settings.timezone)
        now = datetime.now(tz)
        target = now + timedelta(minutes=lead_minutes)

        time_min = (target - timedelta(minutes=tolerance_minutes)).isoformat()
        time_max = (target + timedelta(minutes=tolerance_minutes)).isoformat()

        service = self._client()
        response = (
            service.events()
            .list(
                calendarId=self.settings.google_calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
                showDeleted=False,
                maxResults=250,
            )
            .execute()
        )

        items = response.get("items", [])
        return [event for event in items if self._event_has_datetime_start(event)]

    @staticmethod
    def _event_has_datetime_start(event: dict) -> bool:
        start = event.get("start", {})
        return "dateTime" in start

    @staticmethod
    def extract_start(event: dict) -> datetime:
        return parser.isoparse(event["start"]["dateTime"])
