from datetime import date
from pydantic import BaseModel, Field

class DailySleepRecordCreate(BaseModel):
    record_date: date

    weight_kg: float = Field(gt=0, le=300)

    sleep_duration: float = Field(ge=1, le=24)
    physical_activity: int = Field(ge=0, le=1440)
    stress_level: int = Field(ge=1, le=10)
    heart_rate: int = Field(ge=40, le=200)
    daily_steps: int = Field(ge=0, le=50000)

    systolic: int = Field(ge=70, le=220)
    diastolic: int = Field(ge=40, le=140)
