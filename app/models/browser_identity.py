from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, func
from sqlmodel import SQLModel, Field


class BrowserIdentity(SQLModel, table=True):
    __tablename__ = "browser_identities"

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    user_id: int = Field(
        foreign_key="users.id",
        index=True
    )

    token_hash: str = Field(
        unique=True,
        index=True,
        max_length=64
    )

    created_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(
            DateTime,
            server_default=func.now()
        )
    )
