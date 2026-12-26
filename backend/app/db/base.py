from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase


def utcnow() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """Base SQLAlchemy declarative class."""

    type_annotation_map = {
        datetime: DateTime(timezone=True),
    }
