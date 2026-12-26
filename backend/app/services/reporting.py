import uuid
from collections import Counter
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models.entities import (
    Article,
    Company,
    EventSource,
    IntelligenceEvent,
    Report,
)


def _serialize_report_item(
    event: IntelligenceEvent,
    company_map: dict[str, Company],
    source_urls: dict[str, list[str]],
) -> dict[str, Any]:
    company_name = (
        company_map[event.primary_company_id].name
        if event.primary_company_id and event.primary_company_id in company_map
        else "Industry-Wide"
    )
    return {
        "event_id": event.id,
        "headline": event.title,
        "company": company_name,
        "event_type": event.event_type,
        "category": event.category,
        "summary": event.description,
        "why_it_matters": event.why_it_matters,
        "importance_score": event.importance_score,
        "verification_status": event.verification_status,
        "data_origin": event.data_origin,
        "published_at": event.event_date.isoformat() if event.event_date else None,
        "sources": source_urls.get(event.id, []),
    }


def generate_report(
    db: Session,
    report_type: str,
    *,
    days_lookback: int | None = None,
) -> Report:
    """Build and persist a Daily or Weekly report snapshot from stored events."""
    now = utcnow()
    lookback = days_lookback or (1 if report_type == "daily" else 7)
    period_start = now - timedelta(days=lookback)

    events = db.scalars(
        select(IntelligenceEvent).order_by(IntelligenceEvent.importance_score.desc())
    ).all()
    # Filter by lookback window if events exist within it, otherwise include all recent prototype events
    window_events = [
        e
        for e in events
        if (e.event_date or e.discovered_at).replace(tzinfo=now.tzinfo) >= period_start
    ]
    if not window_events:
        window_events = list(events)

    companies = {c.id: c for c in db.scalars(select(Company)).all()}
    links = db.scalars(select(EventSource)).all()
    articles = {a.id: a for a in db.scalars(select(Article)).all()}

    source_urls: dict[str, list[str]] = {}
    for link in links:
        art = articles.get(link.article_id)
        if art:
            source_urls.setdefault(link.event_id, []).append(art.canonical_url)

    items = [_serialize_report_item(e, companies, source_urls) for e in window_events]
    technical_updates = [i for i in items if i["event_type"] == "technical"]
    business_updates = [i for i in items if i["event_type"] == "business"]
    unverified_or_conflicting = [
        i
        for i in items
        if i["verification_status"] in ("unverified", "partially_verified", "conflicting")
    ]

    company_counts = Counter(i["company"] for i in items)
    tag_counts = Counter(tag for e in window_events for tag in e.technology_tags)
    real_count = sum(1 for e in window_events if e.data_origin == "real_collected")
    demo_count = sum(1 for e in window_events if e.data_origin == "sample_demo")

    company_developments: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        company_developments.setdefault(item["company"], []).append(item)

    if report_type == "daily":
        content: dict[str, Any] = {
            "title": "Daily Voice AI Intelligence Brief",
            "scope_note": "Dashboard-only report (automated email delivery excluded).",
            "executive_summary": (
                f"Tracked {len(items)} Voice AI developments ({len(technical_updates)} technical, "
                f"{len(business_updates)} business) across {len(company_developments)} company/industry groups. "
                f"Includes {real_count} real collected item(s) and {demo_count} sample demonstration item(s)."
            ),
            "important_developments": items[:5],
            "technical_updates": technical_updates,
            "business_updates": business_updates,
            "company_developments": company_developments,
            "new_technologies_and_launches": [
                i
                for i in items
                if i["category"]
                in ("model_release", "product_launch", "research_opensource", "stt_tts")
            ],
            "unverified_or_conflicting": unverified_or_conflicting,
            "source_links": sorted({u for urls in source_urls.values() for u in urls}),
            "data_origin_counts": {"real_collected": real_count, "sample_demo": demo_count},
        }
    else:
        content = {
            "title": "Weekly Voice AI Industry Intelligence Report",
            "scope_note": "Dashboard-only report (automated email delivery excluded).",
            "executive_summary": (
                f"Weekly synthesis covering {len(items)} developments across {len(company_counts)} entities. "
                f"Top technical focus areas: {', '.join(t for t, _ in tag_counts.most_common(4)) or 'Speech AI'}. "
                f"{len(unverified_or_conflicting)} items remain unverified, partially verified, or conflicting."
            ),
            "major_developments": items[:8],
            "technical_trends": [{"topic": k, "mentions": v} for k, v in tag_counts.most_common(8)],
            "company_activity_comparison": [
                {
                    "company": comp,
                    "total": count,
                    "technical": sum(
                        1 for i in items if i["company"] == comp and i["event_type"] == "technical"
                    ),
                    "business": sum(
                        1 for i in items if i["company"] == comp and i["event_type"] == "business"
                    ),
                }
                for comp, count in company_counts.most_common()
            ],
            "important_launches_and_partnerships": [
                i
                for i in items
                if i["category"] in ("product_launch", "partnerships_acquisitions", "model_release")
            ],
            "emerging_technologies": [k for k, _ in tag_counts.most_common(5)],
            "competitive_landscape": (
                "Voice AI agent platforms (Vapi, Retell AI, Bland AI, Synthflow AI, Bolna) continue "
                "converging on low-latency telephony/WebRTC orchestration, while speech model and "
                "infrastructure providers (ElevenLabs, LiveKit, Sarvam AI) differentiate on real-time "
                "multilingual synthesis, open-source agent frameworks, and Indic-language coverage."
            ),
            "unverified_or_conflicting": unverified_or_conflicting,
            "topics_to_monitor_next_week": [
                "Sub-300ms turn-taking and barge-in handling benchmarks in real-time voice agents",
                "Open-source speech-to-speech and WebRTC agent SDK releases on GitHub and arXiv",
                "Indic multilingual voice AI enterprise deployments and telephony integrations",
                "Human review resolution of conflicting latency/pricing claims",
            ],
            "data_origin_counts": {"real_collected": real_count, "sample_demo": demo_count},
        }

    report = Report(
        id=f"rep_{uuid.uuid4().hex[:12]}",
        report_type=report_type,
        period_start=period_start,
        period_end=now,
        content=content,
        generated_at=now,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
