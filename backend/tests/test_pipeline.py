from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.ingestion.extractors.normalizer import normalize_url
from app.schemas import DataOrigin, ProcessArticleRequest, ReviewActionCreate, VerificationStatus
from app.services.queries import (
    compute_dashboard_metrics,
    get_event_detail,
    list_companies_with_stats,
    list_events_filtered,
    submit_event_review,
)
from app.services.reporting import generate_report
from app.services.seed import ensure_seed_data
from app.workflows.pipeline import process_and_store_article


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite:///:memory:")
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    with TestingSession() as session:
        ensure_seed_data(session)
        yield session


def test_normalize_url_strips_tracking_params() -> None:
    cleaned = normalize_url("https://Vapi.AI/blog/?utm_source=x&ref=hn&id=42")
    assert cleaned == "https://vapi.ai/blog?id=42"


def test_seed_populates_watchlist_sources_and_reports(db_session: Session) -> None:
    companies = list_companies_with_stats(db_session)
    names = {c.name for c in companies}
    assert {"Vapi", "Retell AI", "Bland AI", "ElevenLabs", "LiveKit", "Sarvam AI", "Bolna"} <= names

    metrics = compute_dashboard_metrics(db_session)
    assert metrics.total_events >= 6
    assert metrics.sample_demo_events >= 6


def test_demo_items_never_marked_verified(db_session: Session) -> None:
    items, _ = list_events_filtered(db_session, data_origin="sample_demo")
    assert len(items) > 0
    assert all(item.verification_status != VerificationStatus.VERIFIED for item in items)


def test_pipeline_processes_deduplicates_and_supports_review(db_session: Session) -> None:
    req = ProcessArticleRequest(
        title="LiveKit launches real-time WebRTC voice agent TURN optimization",
        url="https://livekit.io/blog/webrtc-turn-optimization?utm_campaign=launch",
        raw_text=(
            "LiveKit introduced an updated WebRTC edge routing mode for real-time voice AI agents. "
            "The update reduces audio packet jitter during SIP and browser barge-in sessions. "
            "Engineering teams can enable the streaming setting in the LiveKit Agents SDK."
        ),
        source_name="LiveKit Blog",
        data_origin=DataOrigin.REAL_COLLECTED,
    )
    first = process_and_store_article(db_session, req)
    assert first.deduplicated is False
    detail = get_event_detail(db_session, first.event_id)
    assert detail.primary_company_name == "LiveKit"
    assert len(detail.claims) >= 2
    assert detail.claims[0].evidence[0].evidence_quote in req.raw_text
    assert detail.verification is not None

    # Repeat submission with tracking query parameter should deduplicate
    second = process_and_store_article(db_session, req)
    assert second.deduplicated is True
    assert second.event_id == first.event_id

    # Human analyst review updates verification status
    review = submit_event_review(
        db_session,
        first.event_id,
        ReviewActionCreate(
            decision=VerificationStatus.VERIFIED,
            notes="Confirmed against LiveKit official changelog.",
            reviewer_name="QA Analyst",
        ),
    )
    assert review.decision == VerificationStatus.VERIFIED
    updated = get_event_detail(db_session, first.event_id)
    assert updated.verification_status == VerificationStatus.VERIFIED


def test_daily_and_weekly_report_generation(db_session: Session) -> None:
    daily = generate_report(db_session, "daily")
    weekly = generate_report(db_session, "weekly")
    assert "executive_summary" in daily.content
    assert "unverified_or_conflicting" in daily.content
    assert "company_activity_comparison" in weekly.content
    assert "topics_to_monitor_next_week" in weekly.content
