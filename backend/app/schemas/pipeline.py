from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import DataOrigin


class ProcessArticleRequest(BaseModel):
    """Interactive request to run the intelligence processing pipeline on raw text."""

    title: str = Field(min_length=3, max_length=512)
    url: str = Field(min_length=5, max_length=1024)
    raw_text: str = Field(min_length=30, max_length=30000)
    source_name: str = Field(default="Manual Submission", max_length=255)
    published_at: datetime | None = None
    data_origin: DataOrigin = DataOrigin.SAMPLE_DEMO


class PipelineStageTrace(BaseModel):
    """Step-by-step trace of how raw text became structured intelligence."""

    stage: str
    status: str
    detail: str


class ProcessArticleResponse(BaseModel):
    """Result of processing an article through the intelligence pipeline."""

    event_id: str
    article_id: str
    deduplicated: bool
    processing_mode: str
    stages: list[PipelineStageTrace] = Field(default_factory=list)
