from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl

from app.schemas.common import CollectionMethod


class SourceConfig(BaseModel):
    """Source registry configuration schema."""

    source_id: str
    name: str
    company_id: str | None = None
    canonical_url: HttpUrl
    source_type: str
    collection_method: CollectionMethod
    feed_url: HttpUrl | None = None
    reliability_tier: int = Field(default=3, ge=1, le=5)
    poll_interval_minutes: int = Field(default=60, ge=1)
    is_enabled: bool = True


class SourceCreate(BaseModel):
    """Payload to register a new source."""

    name: str = Field(min_length=1, max_length=255)
    company_id: str | None = None
    canonical_url: str = Field(min_length=1, max_length=1024)
    source_type: str = Field(min_length=1, max_length=64)
    collection_method: CollectionMethod
    feed_url: str | None = None
    reliability_tier: int = Field(default=3, ge=1, le=5)
    poll_interval_minutes: int = Field(default=60, ge=1)
    is_enabled: bool = True


class SourceUpdate(BaseModel):
    """Payload to update or toggle a source."""

    is_enabled: bool | None = None
    feed_url: str | None = None
    poll_interval_minutes: int | None = Field(default=None, ge=1)
    reliability_tier: int | None = Field(default=None, ge=1, le=5)


class SourceRead(BaseModel):
    """Source registry item returned by APIs."""

    id: str
    name: str
    company_id: str | None = None
    company_name: str | None = None
    canonical_url: str
    source_type: str
    collection_method: str
    feed_url: str | None = None
    reliability_tier: int
    poll_interval_minutes: int
    is_enabled: bool
    last_successful_fetch_at: datetime | None = None
    last_error: str | None = None
    error_count: int = 0


class CollectionRunRead(BaseModel):
    """Collection run execution record."""

    id: str
    source_id: str
    source_name: str
    status: str
    articles_discovered: int
    articles_saved: int
    error_message: str | None = None
    started_at: datetime
    finished_at: datetime | None = None
