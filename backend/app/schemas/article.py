from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import DataOrigin


class ArticleRead(BaseModel):
    """Article summary record."""

    id: str
    source_id: str
    source_name: str | None = None
    title: str
    canonical_url: str
    published_at: datetime | None = None
    discovered_at: datetime
    author: str | None = None
    language: str
    collection_status: str
    data_origin: DataOrigin


class ArticleDetail(ArticleRead):
    """Article detail including extracted text and hash."""

    extracted_text: str | None = None
    content_hash: str | None = None
