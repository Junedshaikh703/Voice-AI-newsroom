from pydantic import BaseModel, Field


class NameCount(BaseModel):
    """Generic label/count pair for charts."""

    name: str
    count: int


class CompanyActivityMetric(BaseModel):
    """Technical vs business activity per company."""

    company: str
    technical: int = 0
    business: int = 0
    total: int = 0


class DashboardMetrics(BaseModel):
    """Overview metrics for the centralized intelligence dashboard."""

    total_events: int
    total_articles: int
    real_collected_events: int
    sample_demo_events: int
    technical_events: int
    business_events: int
    pending_review_count: int
    active_sources_count: int
    total_sources_count: int
    ai_mode: str
    verification_distribution: list[NameCount] = Field(default_factory=list)
    company_activity: list[CompanyActivityMetric] = Field(default_factory=list)
    category_breakdown: list[NameCount] = Field(default_factory=list)
    technology_trends: list[NameCount] = Field(default_factory=list)
