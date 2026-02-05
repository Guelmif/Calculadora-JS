from pydantic import BaseModel


class CronRunResponse(BaseModel):
    processed_events: int
    notified_users: int
    skipped_duplicates: int
