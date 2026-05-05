from pydantic import BaseModel

class Event(BaseModel):
    branch: str
    title: str
    created_date: str
    event_date: str