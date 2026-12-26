import uuid
from collections import Counter
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.base import utcnow
from app.models.entities import (
    AiAnalysis,
    Article,
    Claim,
    ClaimEvidence,
    Company,
    EventSource,
    IntelligenceEvent,
    ReviewAction,
    Source,
    VerificationResult,
)
from app.schemas import (
    AiAnalysisRead,
    ClaimEvidenceRead,
    ClaimRead,
    CompanyActivityMetric,
    CompanyRead,
    DashboardMetrics,
    DataOrigin,
    EventDetail,
    EventRead,
    EventType,
    NameCount,
    ReviewActionCreate,
    ReviewActionRead,
    SourceLinkRead,
    VerificationDetailRead,
    VerificationStatus,
)


def _event_to_read(
    event: IntelligenceEvent,
    company_map: dict[str, Company],
    event_links: list[EventSource],
    article_map: dict[str, Article],
    source_map: dict[str, Source],
    claim_counts: dict[str, int],
) -> EventRead:
    company_name = (
        company_map[event.primary_company_id].name
        if event.primary_company_id and event.primary_company_id in company_map
        else None
    )
    primary_url: str | None = None
    primary_source_name: str | None = None
    for link in event_links:
        art = article_map.get(link.article_id)
        if art is None:
            continue
        if link.is_primary or primary_url is None:
            primary_url = art.canonical_url
            src = source_map.get(art.source_id)
            primary_source_name = src.name if src else None

    return EventRead(
        id=event.id,
        title=event.title,
        description=event.description,
        why_it_matters=event.why_it_matters,
        primary_company_id=event.primary_company_id,
        primary_company_name=company_name,
        related_companies=event.related_companies,
        event_type=EventType(event.event_type),
        category=event.category,
        technology_tags=event.technology_tags,
        event_date=event.event_date,
        discovered_at=event.discovered_at,
        importance_score=event.importance_score,
        verification_status=VerificationStatus(event.verification_status),
        data_origin=DataOrigin(event.data_origin),
        primary_source_url=primary_url,
        primary_source_name=primary_source_name,
        source_count=len(event_links),
        claim_count=claim_counts.get(event.id, 0),
    )


def list_events_filtered(
    db: Session,
    *,
    q: str | None = None,
    company_id: str | None = None,
    event_type: str | None = None,
    category: str | None = None,
    technology: str | None = None,
    verification_status: str | None = None,
    data_origin: str | None = None,
    min_importance: int | None = None,
    days: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[EventRead], int]:
    """Query and filter intelligence events with full source and claim counts."""
    events = db.scalars(
        select(IntelligenceEvent).order_by(
            IntelligenceEvent.event_date.desc(),
            IntelligenceEvent.importance_score.desc(),
        )
    ).all()

    company_map = {c.id: c for c in db.scalars(select(Company)).all()}
    links = db.scalars(select(EventSource)).all()
    articles = {a.id: a for a in db.scalars(select(Article)).all()}
    sources = {s.id: s for s in db.scalars(select(Source)).all()}
    claims = db.scalars(select(Claim)).all()

    links_by_event: dict[str, list[EventSource]] = {}
    for lk in links:
        links_by_event.setdefault(lk.event_id, []).append(lk)

    claim_counts = Counter(c.event_id for c in claims)
    cutoff = (utcnow() - timedelta(days=days)) if days else None

    filtered: list[IntelligenceEvent] = []
    q_lower = q.strip().lower() if q else None
    for ev in events:
        if company_id and ev.primary_company_id != company_id:
            comp = company_map.get(company_id)
            if not comp or comp.name not in ev.related_companies:
                continue
        if event_type and ev.event_type != event_type:
            continue
        if category and ev.category != category:
            continue
        if technology and technology not in ev.technology_tags:
            continue
        if verification_status and ev.verification_status != verification_status:
            continue
        if data_origin and ev.data_origin != data_origin:
            continue
        if min_importance is not None and ev.importance_score < min_importance:
            continue
        if cutoff is not None:
            dt = ev.event_date or ev.discovered_at
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=cutoff.tzinfo)
            if dt < cutoff:
                continue
        if q_lower:
            comp_name = (
                company_map[ev.primary_company_id].name
                if ev.primary_company_id and ev.primary_company_id in company_map
                else ""
            )
            searchable = " ".join(
                [
                    ev.title,
                    ev.description,
                    ev.why_it_matters or "",
                    ev.category,
                    comp_name,
                    " ".join(ev.related_companies),
                    " ".join(ev.technology_tags),
                ]
            ).lower()
            if q_lower not in searchable:
                continue
        filtered.append(ev)

    total = len(filtered)
    sliced = filtered[offset : offset + limit]
    items = [
        _event_to_read(
            ev,
            company_map,
            links_by_event.get(ev.id, []),
            articles,
            sources,
            claim_counts,
        )
        for ev in sliced
    ]
    return items, total


def get_event_detail(db: Session, event_id: str) -> EventDetail:
    """Return full event detail including sources, claims, evidence, verification, and reviews."""
    ev = db.get(IntelligenceEvent, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail=f"Event '{event_id}' not found")

    company_map = {c.id: c for c in db.scalars(select(Company)).all()}
    links = db.scalars(select(EventSource).where(EventSource.event_id == ev.id)).all()
    articles = {a.id: a for a in db.scalars(select(Article)).all()}
    sources = {s.id: s for s in db.scalars(select(Source)).all()}
    claims = db.scalars(select(Claim).where(Claim.event_id == ev.id)).all()
    evidence_rows = db.scalars(select(ClaimEvidence)).all()

    base = _event_to_read(
        ev,
        company_map,
        list(links),
        articles,
        sources,
        {ev.id: len(claims)},
    )

    source_links: list[SourceLinkRead] = []
    for lk in links:
        art = articles.get(lk.article_id)
        if not art:
            continue
        src = sources.get(art.source_id)
        source_links.append(
            SourceLinkRead(
                article_id=art.id,
                title=art.title,
                canonical_url=art.canonical_url,
                source_name=src.name if src else "Unknown Source",
                reliability_tier=src.reliability_tier if src else 3,
                published_at=art.published_at,
                is_primary=lk.is_primary,
            )
        )

    ev_by_claim: dict[str, list[ClaimEvidenceRead]] = {}
    for row in evidence_rows:
        art = articles.get(row.article_id)
        ev_by_claim.setdefault(row.claim_id, []).append(
            ClaimEvidenceRead(
                id=row.id,
                article_id=row.article_id,
                source_url=art.canonical_url if art else None,
                evidence_quote=row.evidence_quote,
                source_location=row.source_location,
                supports_claim=row.supports_claim,
            )
        )

    claim_reads = [
        ClaimRead(
            id=c.id,
            claim_text=c.claim_text,
            verification_status=VerificationStatus(c.verification_status),
            evidence=ev_by_claim.get(c.id, []),
        )
        for c in claims
    ]

    latest_ver = db.scalar(
        select(VerificationResult)
        .where(VerificationResult.event_id == ev.id)
        .order_by(VerificationResult.created_at.desc())
    )
    ver_read = (
        VerificationDetailRead(
            status=VerificationStatus(latest_ver.status),
            evidence_quality_score=latest_ver.evidence_quality_score,
            factors=latest_ver.factors,
            explanation=latest_ver.explanation,
            created_at=latest_ver.created_at,
        )
        if latest_ver
        else None
    )

    latest_ana = db.scalar(
        select(AiAnalysis)
        .where(AiAnalysis.event_id == ev.id)
        .order_by(AiAnalysis.executed_at.desc())
    )
    ana_read = (
        AiAnalysisRead(
            summary=latest_ana.summary,
            why_it_matters=latest_ana.why_it_matters,
            technical_details=latest_ana.technical_details,
            business_details=latest_ana.business_details,
            model_name=latest_ana.model_name,
            prompt_version=latest_ana.prompt_version,
            executed_at=latest_ana.executed_at,
        )
        if latest_ana
        else None
    )

    review_rows = db.scalars(
        select(ReviewAction)
        .where(ReviewAction.event_id == ev.id)
        .order_by(ReviewAction.created_at.desc())
    ).all()
    reviews = [
        ReviewActionRead(
            id=r.id,
            decision=VerificationStatus(r.decision),
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in review_rows
    ]

    return EventDetail(
        **base.model_dump(),
        sources=source_links,
        claims=claim_reads,
        verification=ver_read,
        analysis=ana_read,
        reviews=reviews,
    )


def submit_event_review(
    db: Session,
    event_id: str,
    payload: ReviewActionCreate,
) -> ReviewActionRead:
    """Record a human analyst review decision and update event verification status."""
    ev = db.get(IntelligenceEvent, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail=f"Event '{event_id}' not found")

    action = ReviewAction(
        id=f"rev_{uuid.uuid4().hex[:12]}",
        event_id=ev.id,
        decision=payload.decision.value,
        notes=f"[{payload.reviewer_name}] {payload.notes or ''}".strip(),
    )
    db.add(action)
    ev.verification_status = payload.decision.value

    claims = db.scalars(select(Claim).where(Claim.event_id == ev.id)).all()
    for claim in claims:
        claim.verification_status = payload.decision.value

    db.add(
        VerificationResult(
            id=f"ver_{uuid.uuid4().hex[:12]}",
            event_id=ev.id,
            status=payload.decision.value,
            evidence_quality_score=90.0
            if payload.decision in (VerificationStatus.VERIFIED, VerificationStatus.CORROBORATED)
            else 55.0,
            factors={"reviewed_by": payload.reviewer_name, "human_review": True},
            explanation=(
                f"Updated via human analyst review by {payload.reviewer_name}: "
                f"{payload.notes or 'No additional notes provided.'}"
            ),
        )
    )
    db.commit()
    db.refresh(action)
    return ReviewActionRead(
        id=action.id,
        decision=VerificationStatus(action.decision),
        notes=action.notes,
        created_at=action.created_at,
    )


def list_companies_with_stats(db: Session) -> list[CompanyRead]:
    """Return all watchlist companies along with event activity counts."""
    companies = db.scalars(select(Company).order_by(Company.name)).all()
    events = db.scalars(select(IntelligenceEvent)).all()

    results: list[CompanyRead] = []
    for comp in companies:
        comp_events = [
            e for e in events if e.primary_company_id == comp.id or comp.name in e.related_companies
        ]
        dates = [e.event_date or e.discovered_at for e in comp_events]
        results.append(
            CompanyRead(
                id=comp.id,
                name=comp.name,
                aliases=comp.aliases,
                description=comp.description,
                headquarters=comp.headquarters,
                website_url=comp.website_url,
                docs_url=comp.docs_url,
                is_active=comp.is_active,
                event_count=len(comp_events),
                technical_count=sum(1 for e in comp_events if e.event_type == "technical"),
                business_count=sum(1 for e in comp_events if e.event_type == "business"),
                latest_event_date=max(dates) if dates else None,
            )
        )
    return results


def compute_dashboard_metrics(db: Session) -> DashboardMetrics:
    """Compute overview KPIs and chart series from stored records."""
    settings = get_settings()
    events = db.scalars(select(IntelligenceEvent)).all()
    articles = db.scalars(select(Article)).all()
    sources = db.scalars(select(Source)).all()
    companies = {c.id: c for c in db.scalars(select(Company)).all()}

    ver_counts = Counter(e.verification_status for e in events)
    cat_counts = Counter(e.category for e in events)
    tag_counts = Counter(t for e in events for t in e.technology_tags)

    comp_tech: Counter[str] = Counter()
    comp_biz: Counter[str] = Counter()
    for e in events:
        name = (
            companies[e.primary_company_id].name
            if e.primary_company_id and e.primary_company_id in companies
            else "Industry-Wide"
        )
        if e.event_type == "technical":
            comp_tech[name] += 1
        else:
            comp_biz[name] += 1

    all_comp_names = sorted(set(comp_tech.keys()) | set(comp_biz.keys()))
    company_activity = sorted(
        [
            CompanyActivityMetric(
                company=name,
                technical=comp_tech[name],
                business=comp_biz[name],
                total=comp_tech[name] + comp_biz[name],
            )
            for name in all_comp_names
        ],
        key=lambda item: item.total,
        reverse=True,
    )

    pending = sum(
        1
        for e in events
        if e.verification_status in ("unverified", "partially_verified", "conflicting")
    )

    return DashboardMetrics(
        total_events=len(events),
        total_articles=len(articles),
        real_collected_events=sum(1 for e in events if e.data_origin == "real_collected"),
        sample_demo_events=sum(1 for e in events if e.data_origin == "sample_demo"),
        technical_events=sum(1 for e in events if e.event_type == "technical"),
        business_events=sum(1 for e in events if e.event_type == "business"),
        pending_review_count=pending,
        active_sources_count=sum(1 for s in sources if s.is_enabled),
        total_sources_count=len(sources),
        ai_mode="LLM-Enhanced" if settings.llm_api_key else "Deterministic Heuristic Pipeline",
        verification_distribution=[NameCount(name=k, count=v) for k, v in ver_counts.most_common()],
        company_activity=company_activity,
        category_breakdown=[NameCount(name=k, count=v) for k, v in cat_counts.most_common()],
        technology_trends=[NameCount(name=k, count=v) for k, v in tag_counts.most_common(10)],
    )
