from pydantic import BaseModel

class RegisterRequest(BaseModel):
    username: str
    password: str
    first_name: str
    last_name: str
    email: str