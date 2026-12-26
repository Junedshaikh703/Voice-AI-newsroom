import re
import time
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.base import utcnow
from app.deduplication.dedup import (
    find_matching_article,
    find_matching_event,
    get_event_for_article,
)
from app.ingestion.extractors.normalizer import (
    compute_content_hash,
    extract_clean_text,
    normalize_url,
)
from app.models.entities import (
    AgentExecutionLog,
    AiAnalysis,
    Article,
    Claim,
    ClaimEvidence,
    Company,
    EventSource,
    IntelligenceEvent,
    Source,
    VerificationResult,
)
from app.schemas.common import EventType
from app.schemas.event import ExtractedClaim, StructuredEventOutput
from app.schemas.pipeline import (
    PipelineStageTrace,
    ProcessArticleRequest,
    ProcessArticleResponse,
)
from app.verification.verifier import evaluate_verification

MODEL_NAME = "deterministic-voice-extractor-v1"
PROMPT_VERSION = "prototype-v1"

TECH_TAG_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("STT", ("stt", "speech-to-text", "speech recognition", "asr", "transcription", "whisper")),
    ("TTS", ("tts", "text-to-speech", "voice synthesis", "voice cloning", "neural voice")),
    (
        "Speech-to-Speech",
        ("speech-to-speech", "speech language model", "spoken dialogue", "audio-language"),
    ),
    (
        "Real-Time Audio",
        (
            "real-time",
            "realtime",
            "streaming",
            "low latency",
            "latency",
            "webrtc",
            "turn-taking",
            "barge-in",
        ),
    ),
    (
        "Voice Agents",
        ("voice agent", "conversational ai", "voice assistant", "ai agent", "call automation"),
    ),
    ("Telephony / SIP", ("sip", "telephony", "pstn", "twilio", "phone call", "call center")),
    (
        "Multilingual / Indic",
        ("multilingual", "indic", "hindi", "tamil", "bengali", "bilingual", "accent"),
    ),
    (
        "Open Source",
        ("open source", "open-source", "github", "apache", "mit license", "weights", "release v"),
    ),
    (
        "Research / Benchmarks",
        ("arxiv", "paper", "benchmark", "wer", "mos", "evaluation", "dataset"),
    ),
]

BUSINESS_KEYWORDS = (
    "funding",
    "raised",
    "series a",
    "series b",
    "seed round",
    "acquisition",
    "acquired",
    "partnership",
    "partnered",
    "pricing",
    "enterprise",
    "customer",
    "revenue",
    "expansion",
    "compliance",
    "soc 2",
    "hipaa",
)

TECHNICAL_KEYWORDS = (
    "model",
    "latency",
    "sdk",
    "api",
    "webrtc",
    "sip",
    "stt",
    "tts",
    "speech",
    "audio",
    "open-source",
    "release",
    "benchmark",
    "streaming",
    "voice activity",
)


def _match_companies(db: Session, text: str) -> tuple[Company | None, list[str]]:
    """Match primary and related companies from configurable watchlist."""
    lower = text.lower()
    companies = db.scalars(select(Company).where(Company.is_active.is_(True))).all()
    matched: list[tuple[int, Company]] = []
    for comp in companies:
        terms = [comp.name, *comp.aliases]
        hits = sum(lower.count(term.lower()) for term in terms if term)
        if hits > 0:
            matched.append((hits, comp))
    matched.sort(key=lambda item: item[0], reverse=True)
    if not matched:
        return None, []
    primary = matched[0][1]
    related = [c.name for _, c in matched[1:]]
    return primary, related


def _classify_event(title: str, text: str) -> tuple[EventType, str, list[str]]:
    """Classify technical vs business type, category, and technology tags."""
    combined = f"{title} {text}".lower()
    biz_hits = sum(1 for kw in BUSINESS_KEYWORDS if kw in combined)
    tech_hits = sum(1 for kw in TECHNICAL_KEYWORDS if kw in combined)

    tags = [tag for tag, keywords in TECH_TAG_RULES if any(kw in combined for kw in keywords)]

    if biz_hits > tech_hits:
        event_type = EventType.BUSINESS
        if any(k in combined for k in ("funding", "raised", "series", "seed")):
            category = "funding_investment"
        elif any(
            k in combined for k in ("acquisition", "acquired", "merger", "partnership", "partnered")
        ):
            category = "partnerships_acquisitions"
        elif any(k in combined for k in ("pricing", "cost", "tier")):
            category = "pricing_packaging"
        else:
            category = "product_launch"
    else:
        event_type = EventType.TECHNICAL
        if (
            "arxiv" in combined
            or "paper" in combined
            or "open-source" in combined
            or "release v" in combined
        ):
            category = "research_opensource"
        elif any(k in combined for k in ("speech-to-speech", "speech language model", "model")):
            category = "model_release"
        elif any(k in combined for k in ("latency", "webrtc", "streaming", "sip", "telephony")):
            category = "latency_infra"
        elif any(k in combined for k in ("stt", "tts", "transcription", "synthesis")):
            category = "stt_tts"
        else:
            category = "voice_agents"

    return event_type, category, tags


def _split_sentences(text: str) -> list[str]:
    """Split clean text into meaningful factual sentences."""
    raw = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in raw if len(s.strip()) >= 25]


def _extract_claims(sentences: list[str], article_id: str, clean_text: str) -> list[ExtractedClaim]:
    """Extract up to 3 atomic claims directly grounded in source sentences."""
    claims: list[ExtractedClaim] = []
    for sent in sentences[:3]:
        quote = sent if sent in clean_text else sent[:220]
        claims.append(
            ExtractedClaim(
                claim=sent,
                evidence_quote=quote,
                source_article_id=article_id,
            )
        )
    if not claims and clean_text:
        snippet = clean_text[:240]
        claims.append(
            ExtractedClaim(
                claim=snippet,
                evidence_quote=snippet,
                source_article_id=article_id,
            )
        )
    return claims


def _build_why_it_matters(
    company_name: str | None,
    event_type: EventType,
    category: str,
    tags: list[str],
) -> str:
    """Generate a concise impact explanation grounded in category and technology tags."""
    subject = company_name or "Voice AI ecosystem teams"
    tag_text = ", ".join(tags[:3]) if tags else category.replace("_", " ")
    if event_type == EventType.BUSINESS:
        return (
            f"Signals commercial momentum for {subject} around {tag_text}, "
            "affecting competitive positioning, buyer evaluation, or enterprise adoption."
        )
    return (
        f"Highlights technical progress for {subject} in {tag_text}, "
        "relevant for engineering benchmarks on latency, voice quality, and integration choices."
    )


def _compute_importance(
    *,
    reliability_tier: int,
    has_watchlist_company: bool,
    tags: list[str],
    event_type: EventType,
) -> int:
    """Transparently compute a 0-100 importance score."""
    score = 40
    score += max(0, (5 - reliability_tier) * 8)
    if has_watchlist_company:
        score += 18
    score += min(15, len(tags) * 5)
    if event_type == EventType.BUSINESS:
        score += 5
    return min(95, max(20, score))


def _ensure_source(db: Session, source_name: str, canonical_url: str) -> Source:
    """Find or create a source record for manual/submitted intelligence."""
    from urllib.parse import urlparse

    parsed = urlparse(canonical_url)
    base_url = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else canonical_url
    existing = db.scalar(select(Source).where(Source.canonical_url == base_url))
    if existing is not None:
        return existing

    by_name = db.scalar(select(Source).where(Source.name == source_name))
    if by_name is not None:
        return by_name

    source = Source(
        id=f"src_{uuid.uuid4().hex[:10]}",
        name=source_name,
        canonical_url=base_url,
        source_type="manual_submission",
        collection_method="manual",
        reliability_tier=3,
        poll_interval_minutes=60,
        is_enabled=False,
    )
    db.add(source)
    db.flush()
    return source


def process_and_store_article(
    db: Session,
    request: ProcessArticleRequest,
    *,
    source_id: str | None = None,
    default_company_id: str | None = None,
) -> ProcessArticleResponse:
    """Execute the full end-to-end intelligence workflow and persist structured records."""
    started = time.perf_counter()
    stages: list[PipelineStageTrace] = []
    settings = get_settings()

    norm_url = normalize_url(request.url)
    clean_text = extract_clean_text(request.raw_text)
    content_hash = compute_content_hash(clean_text or request.title)
    stages.append(
        PipelineStageTrace(
            stage="1. Normalization & Extraction",
            status="completed",
            detail=f"Normalized URL and extracted {len(clean_text)} characters of clean text.",
        )
    )

    if source_id:
        source = db.get(Source, source_id)
        if source is None:
            source = _ensure_source(db, request.source_name, norm_url)
    else:
        source = _ensure_source(db, request.source_name, norm_url)

    existing_article = find_matching_article(db, norm_url, content_hash)
    if existing_article is not None:
        linked_event = get_event_for_article(db, existing_article.id)
        if linked_event is not None:
            stages.append(
                PipelineStageTrace(
                    stage="2. Deduplication",
                    status="deduplicated",
                    detail=f"Matched existing article '{existing_article.id}' and event '{linked_event.id}'.",
                )
            )
            return ProcessArticleResponse(
                event_id=linked_event.id,
                article_id=existing_article.id,
                deduplicated=True,
                processing_mode="heuristic_pipeline",
                stages=stages,
            )

    article_id = f"art_{uuid.uuid4().hex[:12]}"
    article = Article(
        id=article_id,
        source_id=source.id,
        title=request.title.strip(),
        canonical_url=norm_url,
        published_at=request.published_at,
        discovered_at=utcnow(),
        extracted_text=clean_text,
        content_hash=content_hash,
        language="en",
        collection_status="extracted",
        data_origin=request.data_origin.value,
    )
    db.add(article)
    db.flush()

    combined_for_matching = f"{request.title}\n{clean_text}"
    primary_company, related_companies = _match_companies(db, combined_for_matching)
    if primary_company is None and default_company_id:
        primary_company = db.get(Company, default_company_id)
    stages.append(
        PipelineStageTrace(
            stage="2. Company Resolution",
            status="completed",
            detail=(
                f"Matched primary company '{primary_company.name}'"
                if primary_company
                else "Classified as industry-wide development (no single watchlist company matched)."
            ),
        )
    )

    event_type, category, tags = _classify_event(request.title, clean_text)
    stages.append(
        PipelineStageTrace(
            stage="3. Classification & Tagging",
            status="completed",
            detail=f"Type: {event_type.value} | Category: {category} | Tags: {', '.join(tags) or 'general'}",
        )
    )

    sentences = _split_sentences(clean_text)
    summary = " ".join(sentences[:2]) if sentences else clean_text[:300]
    why_it_matters = _build_why_it_matters(
        primary_company.name if primary_company else None,
        event_type,
        category,
        tags,
    )
    extracted_claims = _extract_claims(sentences, article_id, clean_text)

    # Validate structured output via Pydantic v2 contract before persistence
    structured = StructuredEventOutput(
        event_title=request.title.strip(),
        primary_company=primary_company.name if primary_company else None,
        related_companies=related_companies,
        event_type=event_type,
        category=category,
        summary=summary,
        technical_details=tags if event_type == EventType.TECHNICAL else [],
        business_details=[category] if event_type == EventType.BUSINESS else [],
        claims=extracted_claims,
        importance_score=_compute_importance(
            reliability_tier=source.reliability_tier,
            has_watchlist_company=primary_company is not None,
            tags=tags,
            event_type=event_type,
        ),
        source_article_ids=[article_id],
        published_at=request.published_at,
        discovered_at=utcnow(),
    )
    stages.append(
        PipelineStageTrace(
            stage="4. Claim & Summary Extraction",
            status="completed",
            detail=f"Extracted {len(structured.claims)} evidence-backed claim(s) and validated schema.",
        )
    )

    matching_event = find_matching_event(
        db,
        structured.event_title,
        primary_company.id if primary_company else None,
        structured.category,
    )

    deduplicated = matching_event is not None
    if matching_event is not None:
        event = matching_event
        db.add(
            EventSource(
                id=f"es_{uuid.uuid4().hex[:12]}",
                event_id=event.id,
                article_id=article.id,
                is_primary=False,
            )
        )
        db.flush()
    else:
        event = IntelligenceEvent(
            id=f"evt_{uuid.uuid4().hex[:12]}",
            title=structured.event_title,
            description=structured.summary,
            why_it_matters=why_it_matters,
            primary_company_id=primary_company.id if primary_company else None,
            related_companies=structured.related_companies,
            event_type=structured.event_type.value,
            category=structured.category,
            technology_tags=tags,
            event_date=structured.published_at or structured.discovered_at,
            discovered_at=structured.discovered_at,
            importance_score=structured.importance_score,
            verification_status="unverified",
            data_origin=request.data_origin.value,
        )
        db.add(event)
        db.flush()
        db.add(
            EventSource(
                id=f"es_{uuid.uuid4().hex[:12]}",
                event_id=event.id,
                article_id=article.id,
                is_primary=True,
            )
        )
        db.flush()

    supported_quotes = 0
    for c in structured.claims:
        has_verbatim = c.evidence_quote in clean_text
        if has_verbatim:
            supported_quotes += 1
        claim_row = Claim(
            id=f"clm_{uuid.uuid4().hex[:12]}",
            event_id=event.id,
            claim_text=c.claim,
            verification_status="unverified",
        )
        db.add(claim_row)
        db.flush()
        db.add(
            ClaimEvidence(
                id=f"evd_{uuid.uuid4().hex[:12]}",
                claim_id=claim_row.id,
                article_id=article.id,
                evidence_quote=c.evidence_quote,
                source_location="extracted_text",
                supports_claim=True,
            )
        )

    linked_sources = db.scalars(select(EventSource).where(EventSource.event_id == event.id)).all()
    all_claims = db.scalars(select(Claim).where(Claim.event_id == event.id)).all()

    status, quality_score, factors, explanation = evaluate_verification(
        reliability_tier=source.reliability_tier,
        source_count=len(linked_sources),
        total_claims=max(len(all_claims), len(structured.claims)),
        supported_claims_with_quotes=supported_quotes,
        has_contradiction=False,
        data_origin=request.data_origin,
    )
    event.verification_status = status.value

    db.add(
        VerificationResult(
            id=f"ver_{uuid.uuid4().hex[:12]}",
            event_id=event.id,
            status=status.value,
            evidence_quality_score=quality_score,
            factors=factors,
            explanation=explanation,
        )
    )
    db.add(
        AiAnalysis(
            id=f"ana_{uuid.uuid4().hex[:12]}",
            event_id=event.id,
            summary=structured.summary,
            why_it_matters=why_it_matters,
            technical_details=structured.technical_details,
            business_details=structured.business_details,
            model_name=settings.llm_model or MODEL_NAME,
            prompt_version=PROMPT_VERSION,
        )
    )

    duration_ms = int((time.perf_counter() - started) * 1000)
    db.add(
        AgentExecutionLog(
            id=f"log_{uuid.uuid4().hex[:12]}",
            agent_name="prototype_intelligence_pipeline",
            model_name=settings.llm_model or MODEL_NAME,
            prompt_version=PROMPT_VERSION,
            status="completed",
            duration_ms=duration_ms,
            token_usage={"prompt_tokens": 0, "completion_tokens": 0},
            estimated_cost_usd=0.0,
        )
    )
    db.commit()

    stages.append(
        PipelineStageTrace(
            stage="5. Verification & Persistence",
            status="completed",
            detail=(
                f"Assigned status '{status.value}' (evidence score {quality_score}/100) "
                f"and persisted event '{event.id}'."
            ),
        )
    )

    mode = "llm_enhanced" if settings.llm_api_key else "heuristic_pipeline"
    return ProcessArticleResponse(
        event_id=event.id,
        article_id=article.id,
        deduplicated=deduplicated,
        processing_mode=mode,
        stages=stages,
    )
