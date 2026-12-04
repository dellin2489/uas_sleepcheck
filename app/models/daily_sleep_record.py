from datetime import date, datetime
from typing import Optional

from sqlmodel import SQLModel, Field
from sqlalchemy import Column, DateTime, func


class DailySleepRecord(SQLModel, table=True):
    __tablename__ = "daily_sleep_records"

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    user_id: int = Field(
        foreign_key="users.id",
        index=True
    )

    period_id: Optional[int] = Field(
        default=None,
        foreign_key="sleep_periods.id",
        index=True
    )

    record_date: date

    weight_kg: float
    bmi: float
    bmi_category: str

    sleep_duration: float
    physical_activity: int
    stress_level: int
    heart_rate: int
    daily_steps: int

    systolic: int
    diastolic: int

    created_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(
            DateTime,
            server_default=func.now()
        )
    )