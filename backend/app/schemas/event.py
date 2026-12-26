from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import DataOrigin, EventType, VerificationStatus


class ExtractedClaim(BaseModel):
    """Atomic claim paired with source evidence quote."""

    claim: str
    evidence_quote: str
    source_article_id: str


class StructuredEventOutput(BaseModel):
    """Validated structured event schema shared across pipeline and APIs."""

    event_title: str
    primary_company: str | None = None
    related_companies: list[str] = Field(default_factory=list)
    event_type: EventType
    category: str
    summary: str
    technical_details: list[str] = Field(default_factory=list)
    business_details: list[str] = Field(default_factory=list)
    claims: list[ExtractedClaim] = Field(default_factory=list)
    importance_score: int = Field(default=50, ge=0, le=100)
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    source_article_ids: list[str] = Field(default_factory=list)
    published_at: datetime | None = None
    discovered_at: datetime


class SourceLinkRead(BaseModel):
    """Source attribution link attached to an event."""

    article_id: str
    title: str
    canonical_url: str
    source_name: str
    reliability_tier: int
    published_at: datetime | None = None
    is_primary: bool


class ClaimEvidenceRead(BaseModel):
    """Evidence snippet supporting or contradicting a claim."""

    id: str
    article_id: str
    source_url: str | None = None
    evidence_quote: str
    source_location: str | None = None
    supports_claim: bool


class ClaimRead(BaseModel):
    """Claim with attached evidence records."""

    id: str
    claim_text: str
    verification_status: VerificationStatus
    evidence: list[ClaimEvidenceRead] = Field(default_factory=list)


class VerificationDetailRead(BaseModel):
    """Transparent verification breakdown and explanation."""

    status: VerificationStatus
    evidence_quality_score: float
    factors: dict[str, Any] = Field(default_factory=dict)
    explanation: str
    created_at: datetime


class AiAnalysisRead(BaseModel):
    """AI extraction summary and model/prompt metadata."""

    summary: str
    why_it_matters: str | None = None
    technical_details: list[str] = Field(default_factory=list)
    business_details: list[str] = Field(default_factory=list)
    model_name: str
    prompt_version: str
    executed_at: datetime


class ReviewActionCreate(BaseModel):
    """Human analyst review submission."""

    decision: VerificationStatus
    notes: str | None = Field(default=None, max_length=2000)
    reviewer_name: str = Field(default="Analyst", max_length=128)


class ReviewActionRead(BaseModel):
    """Recorded human analyst review."""

    id: str
    decision: VerificationStatus
    notes: str | None = None
    created_at: datetime


class EventRead(BaseModel):
    """Intelligence event list card model."""

    id: str
    title: str
    description: str
    why_it_matters: str | None = None
    primary_company_id: str | None = None
    primary_company_name: str | None = None
    related_companies: list[str] = Field(default_factory=list)
    event_type: EventType
    category: str
    technology_tags: list[str] = Field(default_factory=list)
    event_date: datetime | None = None
    discovered_at: datetime
    importance_score: int
    verification_status: VerificationStatus
    data_origin: DataOrigin
    primary_source_url: str | None = None
    primary_source_name: str | None = None
    source_count: int = 1
    claim_count: int = 0


class EventDetail(EventRead):
    """Full intelligence event detail with claims, evidence, verification, and reviews."""

    sources: list[SourceLinkRead] = Field(default_factory=list)
    claims: list[ClaimRead] = Field(default_factory=list)
    verification: VerificationDetailRead | None = None
    analysis: AiAnalysisRead | None = None
    reviews: list[ReviewActionRead] = Field(default_factory=list)
