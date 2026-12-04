from typing import Optional
from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    nama: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., ge=10, le=100)
    gender: str = Field(..., pattern="^(Male|Female)$")
    occupation: Optional[str] = Field(default=None, max_length=100)
    height_cm: float = Field(..., ge=100, le=250)