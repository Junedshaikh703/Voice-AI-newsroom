import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.ingestion.connectors.collector import collect_from_source
from app.models.entities import Article, CollectionRun, Company, Report, Source
from app.schemas import (
    ArticleDetail,
    ArticleRead,
    CollectionRunRead,
    CompanyCreate,
    CompanyRead,
    CompanyUpdate,
    DashboardMetrics,
    DataOrigin,
    EventDetail,
    EventRead,
    PaginatedResponse,
    ProcessArticleRequest,
    ProcessArticleResponse,
    ReportGenerateRequest,
    ReportRead,
    ReviewActionCreate,
    ReviewActionRead,
    SourceCreate,
    SourceRead,
    SourceUpdate,
)
from app.services.queries import (
    compute_dashboard_metrics,
    get_event_detail,
    list_companies_with_stats,
    list_events_filtered,
    submit_event_review,
)
from app.services.reporting import generate_report
from app.workflows.pipeline import process_and_store_article

api_router = APIRouter()


@api_router.get("/status", tags=["system"])
def get_api_status() -> dict[str, str]:
    """Return API v1 readiness metadata."""
    return {"api": "v1", "status": "ready"}


@api_router.get("/metrics", response_model=DashboardMetrics, tags=["metrics"])
def get_dashboard_metrics(db: Session = Depends(get_db)) -> DashboardMetrics:
    """Return KPIs and chart data for the overview dashboard."""
    return compute_dashboard_metrics(db)


@api_router.get("/companies", response_model=list[CompanyRead], tags=["companies"])
def list_companies(db: Session = Depends(get_db)) -> list[CompanyRead]:
    """List watchlist companies with intelligence event counts."""
    return list_companies_with_stats(db)


@api_router.post("/companies", response_model=CompanyRead, status_code=201, tags=["companies"])
def create_company(payload: CompanyCreate, db: Session = Depends(get_db)) -> CompanyRead:
    """Add a new company to the configurable watchlist."""
    existing = db.scalar(select(Company).where(Company.name == payload.name.strip()))
    if existing is not None:
        raise HTTPException(status_code=409, detail=f"Company '{payload.name}' already exists")
    company = Company(
        id=f"comp_{uuid.uuid4().hex[:10]}",
        name=payload.name.strip(),
        aliases=payload.aliases,
        description=payload.description,
        headquarters=payload.headquarters,
        website_url=payload.website_url,
        docs_url=payload.docs_url,
        is_active=payload.is_active,
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return CompanyRead(
        id=company.id,
        name=company.name,
        aliases=company.aliases,
        description=company.description,
        headquarters=company.headquarters,
        website_url=company.website_url,
        docs_url=company.docs_url,
        is_active=company.is_active,
    )


@api_router.patch("/companies/{company_id}", response_model=CompanyRead, tags=["companies"])
def update_company(
    company_id: str,
    payload: CompanyUpdate,
    db: Session = Depends(get_db),
) -> CompanyRead:
    """Update watchlist company metadata or active flag."""
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail=f"Company '{company_id}' not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(company, field, value)
    db.commit()
    for item in list_companies_with_stats(db):
        if item.id == company_id:
            return item
    raise HTTPException(status_code=404, detail=f"Company '{company_id}' not found")


@api_router.get("/sources", response_model=list[SourceRead], tags=["sources"])
def list_sources(db: Session = Depends(get_db)) -> list[SourceRead]:
    """List registered sources and collection health."""
    sources = db.scalars(select(Source).order_by(Source.reliability_tier, Source.name)).all()
    companies = {c.id: c.name for c in db.scalars(select(Company)).all()}
    return [
        SourceRead(
            id=s.id,
            name=s.name,
            company_id=s.company_id,
            company_name=companies.get(s.company_id) if s.company_id else None,
            canonical_url=s.canonical_url,
            source_type=s.source_type,
            collection_method=s.collection_method,
            feed_url=s.feed_url,
            reliability_tier=s.reliability_tier,
            poll_interval_minutes=s.poll_interval_minutes,
            is_enabled=s.is_enabled,
            last_successful_fetch_at=s.last_successful_fetch_at,
            last_error=s.last_error,
            error_count=s.error_count,
        )
        for s in sources
    ]


@api_router.post("/sources", response_model=SourceRead, status_code=201, tags=["sources"])
def create_source(payload: SourceCreate, db: Session = Depends(get_db)) -> SourceRead:
    """Register a new intelligence source."""
    existing = db.scalar(select(Source).where(Source.canonical_url == payload.canonical_url))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Source with this canonical URL already exists")
    src = Source(
        id=f"src_{uuid.uuid4().hex[:10]}",
        name=payload.name,
        company_id=payload.company_id,
        canonical_url=payload.canonical_url,
        source_type=payload.source_type,
        collection_method=payload.collection_method.value,
        feed_url=payload.feed_url,
        reliability_tier=payload.reliability_tier,
        poll_interval_minutes=payload.poll_interval_minutes,
        is_enabled=payload.is_enabled,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return SourceRead(
        id=src.id,
        name=src.name,
        company_id=src.company_id,
        canonical_url=src.canonical_url,
        source_type=src.source_type,
        collection_method=src.collection_method,
        feed_url=src.feed_url,
        reliability_tier=src.reliability_tier,
        poll_interval_minutes=src.poll_interval_minutes,
        is_enabled=src.is_enabled,
        last_successful_fetch_at=src.last_successful_fetch_at,
        last_error=src.last_error,
        error_count=src.error_count,
    )


@api_router.patch("/sources/{source_id}", response_model=SourceRead, tags=["sources"])
def update_source(
    source_id: str,
    payload: SourceUpdate,
    db: Session = Depends(get_db),
) -> SourceRead:
    """Enable, disable, or update a registered source."""
    src = db.get(Source, source_id)
    if src is None:
        raise HTTPException(status_code=404, detail=f"Source '{source_id}' not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(src, field, value)
    db.commit()
    db.refresh(src)
    company = db.get(Company, src.company_id) if src.company_id else None
    return SourceRead(
        id=src.id,
        name=src.name,
        company_id=src.company_id,
        company_name=company.name if company else None,
        canonical_url=src.canonical_url,
        source_type=src.source_type,
        collection_method=src.collection_method,
        feed_url=src.feed_url,
        reliability_tier=src.reliability_tier,
        poll_interval_minutes=src.poll_interval_minutes,
        is_enabled=src.is_enabled,
        last_successful_fetch_at=src.last_successful_fetch_at,
        last_error=src.last_error,
        error_count=src.error_count,
    )


@api_router.post("/sources/{source_id}/collect", response_model=CollectionRunRead, tags=["sources"])
def trigger_source_collection(
    source_id: str,
    max_items: int = Query(default=5, ge=1, le=25),
    db: Session = Depends(get_db),
) -> CollectionRunRead:
    """Run live collection on a specific source."""
    src = db.get(Source, source_id)
    if src is None:
        raise HTTPException(status_code=404, detail=f"Source '{source_id}' not found")
    run = collect_from_source(db, src, max_items=max_items)
    return CollectionRunRead(
        id=run.id,
        source_id=run.source_id,
        source_name=src.name,
        status=run.status,
        articles_discovered=run.articles_discovered,
        articles_saved=run.articles_saved,
        error_message=run.error_message,
        started_at=run.started_at,
        finished_at=run.finished_at,
    )


@api_router.post("/sources/collect-all", response_model=list[CollectionRunRead], tags=["sources"])
def trigger_all_enabled_collections(
    max_items: int = Query(default=3, ge=1, le=10),
    db: Session = Depends(get_db),
) -> list[CollectionRunRead]:
    """Run live collection across all enabled RSS/API sources."""
    enabled = db.scalars(
        select(Source).where(Source.is_enabled.is_(True)).order_by(Source.reliability_tier)
    ).all()
    runs: list[CollectionRunRead] = []
    for src in enabled:
        run = collect_from_source(db, src, max_items=max_items)
        runs.append(
            CollectionRunRead(
                id=run.id,
                source_id=run.source_id,
                source_name=src.name,
                status=run.status,
                articles_discovered=run.articles_discovered,
                articles_saved=run.articles_saved,
                error_message=run.error_message,
                started_at=run.started_at,
                finished_at=run.finished_at,
            )
        )
    return runs


@api_router.get("/collection-runs", response_model=list[CollectionRunRead], tags=["sources"])
def list_collection_runs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CollectionRunRead]:
    """List recent source collection runs."""
    runs = db.scalars(
        select(CollectionRun).order_by(CollectionRun.started_at.desc()).limit(limit)
    ).all()
    sources = {s.id: s.name for s in db.scalars(select(Source)).all()}
    return [
        CollectionRunRead(
            id=r.id,
            source_id=r.source_id,
            source_name=sources.get(r.source_id, r.source_id),
            status=r.status,
            articles_discovered=r.articles_discovered,
            articles_saved=r.articles_saved,
            error_message=r.error_message,
            started_at=r.started_at,
            finished_at=r.finished_at,
        )
        for r in runs
    ]


@api_router.get("/articles", response_model=PaginatedResponse[ArticleRead], tags=["articles"])
def list_articles(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ArticleRead]:
    """List collected and demonstration articles."""
    all_rows = db.scalars(select(Article).order_by(Article.discovered_at.desc())).all()
    sources = {s.id: s.name for s in db.scalars(select(Source)).all()}
    sliced = all_rows[offset : offset + limit]
    items = [
        ArticleRead(
            id=a.id,
            source_id=a.source_id,
            source_name=sources.get(a.source_id),
            title=a.title,
            canonical_url=a.canonical_url,
            published_at=a.published_at,
            discovered_at=a.discovered_at,
            author=a.author,
            language=a.language,
            collection_status=a.collection_status,
            data_origin=DataOrigin(a.data_origin),
        )
        for a in sliced
    ]
    return PaginatedResponse(items=items, total=len(all_rows), limit=limit, offset=offset)


@api_router.get("/articles/{article_id}", response_model=ArticleDetail, tags=["articles"])
def get_article(article_id: str, db: Session = Depends(get_db)) -> ArticleDetail:
    """Retrieve raw article metadata and extracted text."""
    art = db.get(Article, article_id)
    if art is None:
        raise HTTPException(status_code=404, detail=f"Article '{article_id}' not found")
    src = db.get(Source, art.source_id)
    return ArticleDetail(
        id=art.id,
        source_id=art.source_id,
        source_name=src.name if src else None,
        title=art.title,
        canonical_url=art.canonical_url,
        published_at=art.published_at,
        discovered_at=art.discovered_at,
        author=art.author,
        language=art.language,
        collection_status=art.collection_status,
        data_origin=DataOrigin(art.data_origin),
        extracted_text=art.extracted_text,
        content_hash=art.content_hash,
    )


@api_router.get("/events", response_model=PaginatedResponse[EventRead], tags=["events"])
def list_events(
    q: str | None = None,
    company_id: str | None = None,
    event_type: str | None = None,
    category: str | None = None,
    technology: str | None = None,
    verification_status: str | None = None,
    data_origin: str | None = None,
    min_importance: int | None = Query(default=None, ge=0, le=100),
    days: int | None = Query(default=None, ge=1, le=365),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[EventRead]:
    """Search and filter canonical intelligence events."""
    items, total = list_events_filtered(
        db,
        q=q,
        company_id=company_id,
        event_type=event_type,
        category=category,
        technology=technology,
        verification_status=verification_status,
        data_origin=data_origin,
        min_importance=min_importance,
        days=days,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@api_router.get("/events/{event_id}", response_model=EventDetail, tags=["events"])
def get_event(event_id: str, db: Session = Depends(get_db)) -> EventDetail:
    """Return event details, extracted claims, evidence quotes, and verification."""
    return get_event_detail(db, event_id)


@api_router.post("/events/{event_id}/review", response_model=ReviewActionRead, tags=["events"])
def review_event(
    event_id: str,
    payload: ReviewActionCreate,
    db: Session = Depends(get_db),
) -> ReviewActionRead:
    """Submit a human analyst review decision on an event."""
    return submit_event_review(db, event_id, payload)


@api_router.post("/pipeline/process", response_model=ProcessArticleResponse, tags=["pipeline"])
def run_pipeline_on_article(
    payload: ProcessArticleRequest,
    db: Session = Depends(get_db),
) -> ProcessArticleResponse:
    """Interactively process raw text/HTML into a structured, verified event."""
    return process_and_store_article(db, payload)


@api_router.get("/reports", response_model=list[ReportRead], tags=["reports"])
def list_reports(
    report_type: str | None = Query(default=None, pattern="^(daily|weekly)$"),
    db: Session = Depends(get_db),
) -> list[ReportRead]:
    """List generated daily and weekly report snapshots."""
    query = select(Report).order_by(Report.generated_at.desc())
    if report_type:
        query = query.where(Report.report_type == report_type)
    rows = db.scalars(query).all()
    return [
        ReportRead(
            id=r.id,
            report_type=r.report_type,
            period_start=r.period_start,
            period_end=r.period_end,
            content=r.content,
            generated_at=r.generated_at,
        )
        for r in rows
    ]


@api_router.post("/reports/generate", response_model=ReportRead, status_code=201, tags=["reports"])
def create_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
) -> ReportRead:
    """Generate and store a new daily or weekly report snapshot."""
    report = generate_report(
        db,
        payload.report_type,
        days_lookback=payload.days_lookback,
    )
    return ReportRead(
        id=report.id,
        report_type=report.report_type,
        period_start=report.period_start,
        period_end=report.period_end,
        content=report.content,
        generated_at=report.generated_at,
    )


@api_router.get("/settings/summary", tags=["system"])
def get_settings_summary() -> dict[str, object]:
    """Return non-sensitive runtime configuration for the Settings page."""
    settings = get_settings()
    db_kind = (
        "SQLite (Local Prototype)" if settings.database_url.startswith("sqlite") else "PostgreSQL"
    )
    return {
        "app_env": settings.app_env,
        "database_backend": db_kind,
        "llm_configured": bool(settings.llm_api_key),
        "llm_provider": settings.llm_provider or "none (using deterministic pipeline)",
        "collection_interval_minutes": settings.collection_interval_minutes,
        "max_articles_per_source_per_run": settings.max_articles_per_source_per_run,
        "email_notifications": "Excluded by project scope (dashboard-only reports)",
    }
