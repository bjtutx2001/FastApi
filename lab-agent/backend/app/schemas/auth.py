from pydantic import BaseModel

class LoginRequest(BaseModel):
    uesername: str
    password: str