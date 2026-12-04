from pydantic import BaseModel, Field
from typing import Optional


class UserCreate(BaseModel):
    nama: str = Field(min_length=1, max_length=100)
    gender: str = Field(pattern="^(Male|Female)$")
    age: int = Field(ge=10, le=100)
    occupation: Optional[str] = Field(default=None, max_length=100)
    height_cm: float = Field(gt=0, le=250)
