from pydantic import BaseModel

class MilitaryService(BaseModel):
    id: int | None = None
    branch: str
    year_start: int
    year_end: int