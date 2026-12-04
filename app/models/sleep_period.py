from datetime import date, datetime
from typing import Optional

from sqlalchemy import Column, DateTime, func
from sqlmodel import SQLModel, Field


class SleepPeriod(SQLModel, table=True):
    __tablename__ = "sleep_periods"

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    user_id: int = Field(
        foreign_key="users.id",
        index=True
    )

    start_date: Optional[date] = None
    end_date: Optional[date] = None

    status: str = Field(
        default="in_progress",
        max_length=20
    )

    created_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(
            DateTime,
            server_default=func.now()
        )
    )
