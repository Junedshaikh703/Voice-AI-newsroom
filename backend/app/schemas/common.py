from enum import StrEnum
from typing import TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class VerificationStatus(StrEnum):
    """Supported claim/event verification statuses."""

    VERIFIED = "verified"
    CORROBORATED = "corroborated"
    PARTIALLY_VERIFIED = "partially_verified"
    UNVERIFIED = "unverified"
    CONFLICTING = "conflicting"
    REJECTED = "rejected"


class EventType(StrEnum):
    """Top-level intelligence event classification."""

    TECHNICAL = "technical"
    BUSINESS = "business"


class CollectionMethod(StrEnum):
    """Supported source ingestion methods."""

    RSS = "rss"
    API = "api"
    WEB_PAGE = "web_page"
    MANUAL = "manual"


class DataOrigin(StrEnum):
    """Distinguishes real collected records from curated demonstration data."""

    REAL_COLLECTED = "real_collected"
    SAMPLE_DEMO = "sample_demo"


class UserRoleName(StrEnum):
    """Dashboard RBAC roles."""

    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class PaginatedResponse[T](BaseModel):
    """Standard paginated API list response."""

    items: list[T] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0
