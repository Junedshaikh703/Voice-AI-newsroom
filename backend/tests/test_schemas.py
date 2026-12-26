from datetime import UTC, datetime

from app.schemas import (
    CollectionMethod,
    EventType,
    SourceConfig,
    StructuredEventOutput,
    VerificationStatus,
)


def test_source_config_validates_example() -> None:
    source = SourceConfig(
        source_id="src_vapi_blog",
        name="Vapi Blog",
        company_id="company_vapi",
        canonical_url="https://vapi.ai/blog",
        source_type="official_blog",
        collection_method=CollectionMethod.WEB_PAGE,
        feed_url=None,
        reliability_tier=1,
        poll_interval_minutes=60,
        is_enabled=True,
    )
    assert source.source_id == "src_vapi_blog"
    assert source.reliability_tier == 1


def test_structured_event_output_validates_example() -> None:
    event = StructuredEventOutput(
        event_title="Example voice model release",
        primary_company="Example Company",
        related_companies=[],
        event_type=EventType.TECHNICAL,
        category="model_release",
        summary="Short factual summary.",
        claims=[
            {
                "claim": "The provider announced a new streaming speech model.",
                "evidence_quote": "Relevant text copied from the source.",
                "source_article_id": "article_123",
            }
        ],
        importance_score=70,
        verification_status=VerificationStatus.UNVERIFIED,
        source_article_ids=["article_123"],
        published_at=None,
        discovered_at=datetime.now(UTC),
    )
    assert event.event_type == EventType.TECHNICAL
    assert event.verification_status == VerificationStatus.UNVERIFIED
    assert len(event.claims) == 1
