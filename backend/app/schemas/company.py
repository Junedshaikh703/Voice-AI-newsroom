from datetime import datetime

from pydantic import BaseModel, Field


class CompanyCreate(BaseModel):
    """Payload to add a new company to the watchlist."""

    name: str = Field(min_length=1, max_length=255)
    aliases: list[str] = Field(default_factory=list)
    description: str | None = None
    headquarters: str | None = None
    website_url: str | None = None
    docs_url: str | None = None
    is_active: bool = True


class CompanyUpdate(BaseModel):
    """Payload to update a watchlist company."""

    aliases: list[str] | None = None
    description: str | None = None
    headquarters: str | None = None
    website_url: str | None = None
    docs_url: str | None = None
    is_active: bool | None = None


class CompanyRead(BaseModel):
    """Company summary returned by list/detail APIs."""

    id: str
    name: str
    aliases: list[str]
    description: str | None = None
    headquarters: str | None = None
    website_url: str | None = None
    docs_url: str | None = None
    is_active: bool
    event_count: int = 0
    technical_count: int = 0
    business_count: int = 0
    latest_event_date: datetime | None = None
