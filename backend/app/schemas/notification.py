from pydantic import BaseModel, ConfigDict
from datetime import datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
