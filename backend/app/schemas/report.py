from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ReportGenerateRequest(BaseModel):
    """Request to generate a daily or weekly dashboard report."""

    report_type: str = Field(pattern="^(daily|weekly)$")
    days_lookback: int | None = Field(default=None, ge=1, le=90)


class ReportRead(BaseModel):
    """Stored daily or weekly report snapshot."""

    id: str
    report_type: str
    period_start: datetime
    period_end: datetime
    content: dict[str, Any]
    generated_at: datetime
