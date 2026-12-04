from datetime import date, datetime
from typing import Optional

from sqlalchemy import Column, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class Prediction(SQLModel, table=True):
    __tablename__ = "predictions"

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
        index=True,
        unique=True
    )

    start_date: date
    end_date: date

    knn_label: str = Field(max_length=50)

    knn_proba: dict = Field(
        sa_column=Column(JSONB, nullable=False)
    )

    created_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(
            DateTime,
            server_default=func.now()
        )
    )
