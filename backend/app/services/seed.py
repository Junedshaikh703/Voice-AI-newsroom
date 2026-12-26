import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.ingestion.extractors.normalizer import compute_content_hash
from app.models.entities import (
    AiAnalysis,
    Article,
    Claim,
    ClaimEvidence,
    Company,
    EventSource,
    IntelligenceEvent,
    Report,
    Source,
    VerificationResult,
)
from app.schemas.common import DataOrigin, VerificationStatus
from app.schemas.pipeline import ProcessArticleRequest
from app.services.reporting import generate_report
from app.verification.verifier import evaluate_verification
from app.workflows.pipeline import process_and_store_article

WATCHLIST_COMPANIES: list[dict[str, Any]] = [
    {
        "id": "comp_vapi",
        "name": "Vapi",
        "aliases": ["Vapi AI", "vapi.ai"],
        "description": "Developer platform for building, testing, and deploying real-time voice AI agents over telephony and WebRTC.",
        "headquarters": "San Francisco, USA",
        "website_url": "https://vapi.ai/",
        "docs_url": "https://docs.vapi.ai/",
    },
    {
        "id": "comp_retell",
        "name": "Retell AI",
        "aliases": ["Retell", "retellai.com"],
        "description": "Conversational voice AI platform focused on low-latency phone agents, turn-taking, and enterprise call workflows.",
        "headquarters": "San Francisco, USA",
        "website_url": "https://www.retellai.com/",
        "docs_url": "https://docs.retellai.com/",
    },
    {
        "id": "comp_bland",
        "name": "Bland AI",
        "aliases": ["Bland", "bland.ai"],
        "description": "Enterprise AI phone calling platform for automated outbound and inbound conversational voice workflows.",
        "headquarters": "San Francisco, USA",
        "website_url": "https://www.bland.ai/",
        "docs_url": "https://docs.bland.ai/",
    },
    {
        "id": "comp_elevenlabs",
        "name": "ElevenLabs",
        "aliases": ["Eleven Labs", "elevenlabs.io"],
        "description": "Speech AI research and product company specializing in expressive TTS, voice cloning, conversational AI, and dubbing.",
        "headquarters": "New York / London",
        "website_url": "https://elevenlabs.io/",
        "docs_url": "https://elevenlabs.io/docs",
    },
    {
        "id": "comp_synthflow",
        "name": "Synthflow AI",
        "aliases": ["Synthflow", "synthflow.ai"],
        "description": "No-code voice AI agent builder for SMB and enterprise telephony, appointment booking, and CRM integrations.",
        "headquarters": "Berlin, Germany",
        "website_url": "https://synthflow.ai/",
        "docs_url": None,
    },
    {
        "id": "comp_livekit",
        "name": "LiveKit",
        "aliases": ["LiveKit Agents", "livekit.io"],
        "description": "Open-source WebRTC infrastructure and multimodal Agents framework for low-latency real-time voice and video AI.",
        "headquarters": "San Francisco, USA",
        "website_url": "https://livekit.io/",
        "docs_url": "https://docs.livekit.io/",
    },
    {
        "id": "comp_sarvam",
        "name": "Sarvam AI",
        "aliases": ["Sarvam", "sarvam.ai"],
        "description": "Indian full-stack generative AI platform building sovereign voice, STT/TTS, and multilingual Indic-language models.",
        "headquarters": "Bengaluru, India",
        "website_url": "https://www.sarvam.ai/",
        "docs_url": "https://docs.sarvam.ai/",
    },
    {
        "id": "comp_bolna",
        "name": "Bolna",
        "aliases": ["Bolna AI", "bolna.ai"],
        "description": "Voice AI agent platform tailored for Indian languages, accents, and high-volume telephony orchestration.",
        "headquarters": "Bengaluru, India",
        "website_url": "https://www.bolna.ai/",
        "docs_url": None,
    },
]

INITIAL_SOURCES: list[dict[str, Any]] = [
    {
        "id": "src_arxiv_speech",
        "name": "arXiv Speech & Audio AI",
        "company_id": None,
        "canonical_url": "https://arxiv.org/",
        "source_type": "research_api",
        "collection_method": "api",
        "feed_url": "https://export.arxiv.org/api/query?search_query=all:%22speech+language+model%22+OR+all:%22text-to-speech%22&start=0&max_results=5&sortBy=submittedDate&sortOrder=descending",
        "reliability_tier": 2,
        "poll_interval_minutes": 180,
        "is_enabled": True,
    },
    {
        "id": "src_github_livekit",
        "name": "LiveKit GitHub Releases",
        "company_id": "comp_livekit",
        "canonical_url": "https://github.com/livekit/livekit",
        "source_type": "github_releases",
        "collection_method": "rss",
        "feed_url": "https://github.com/livekit/livekit/releases.atom",
        "reliability_tier": 1,
        "poll_interval_minutes": 120,
        "is_enabled": True,
    },
    {
        "id": "src_github_pipecat",
        "name": "Pipecat Voice Framework Releases",
        "company_id": None,
        "canonical_url": "https://github.com/pipecat-ai/pipecat",
        "source_type": "github_releases",
        "collection_method": "rss",
        "feed_url": "https://github.com/pipecat-ai/pipecat/releases.atom",
        "reliability_tier": 2,
        "poll_interval_minutes": 120,
        "is_enabled": True,
    },
    {
        "id": "src_techcrunch_rss",
        "name": "TechCrunch Feed",
        "company_id": None,
        "canonical_url": "https://techcrunch.com/",
        "source_type": "news_rss",
        "collection_method": "rss",
        "feed_url": "https://techcrunch.com/feed/",
        "reliability_tier": 3,
        "poll_interval_minutes": 60,
        "is_enabled": True,
    },
    {
        "id": "src_vapi_blog",
        "name": "Vapi Blog (Official Site)",
        "company_id": "comp_vapi",
        "canonical_url": "https://vapi.ai/blog",
        "source_type": "official_blog",
        "collection_method": "web_page",
        "feed_url": None,
        "reliability_tier": 1,
        "poll_interval_minutes": 60,
        "is_enabled": False,
    },
    {
        "id": "src_elevenlabs_blog",
        "name": "ElevenLabs Blog (Official Site)",
        "company_id": "comp_elevenlabs",
        "canonical_url": "https://elevenlabs.io/blog",
        "source_type": "official_blog",
        "collection_method": "web_page",
        "feed_url": None,
        "reliability_tier": 1,
        "poll_interval_minutes": 60,
        "is_enabled": False,
    },
    {
        "id": "src_retell_blog",
        "name": "Retell AI Blog (Official Site)",
        "company_id": "comp_retell",
        "canonical_url": "https://www.retellai.com/blog",
        "source_type": "official_blog",
        "collection_method": "web_page",
        "feed_url": None,
        "reliability_tier": 1,
        "poll_interval_minutes": 60,
        "is_enabled": False,
    },
    {
        "id": "src_sarvam_site",
        "name": "Sarvam AI Official Site",
        "company_id": "comp_sarvam",
        "canonical_url": "https://www.sarvam.ai/",
        "source_type": "official_site",
        "collection_method": "web_page",
        "feed_url": None,
        "reliability_tier": 1,
        "poll_interval_minutes": 120,
        "is_enabled": False,
    },
    {
        "id": "src_bolna_site",
        "name": "Bolna Official Site",
        "company_id": "comp_bolna",
        "canonical_url": "https://www.bolna.ai/",
        "source_type": "official_site",
        "collection_method": "web_page",
        "feed_url": None,
        "reliability_tier": 1,
        "poll_interval_minutes": 120,
        "is_enabled": False,
    },
]


def _seed_sample_demonstration_records(db: Session) -> None:
    """Seed clearly labeled sample demonstration events using verified official reference URLs."""
    now = utcnow()
    demo_items: list[dict[str, Any]] = [
        {
            "source_id": "src_vapi_blog",
            "source_name": "Vapi Blog (Official Site)",
            "title": "[Sample Demo] Vapi real-time voice agent orchestration and SIP telephony capabilities",
            "url": "https://vapi.ai/blog?demo=voice-orchestration",
            "published_at": now - timedelta(hours=6),
            "raw_text": (
                "Illustrative demonstration record based on Vapi's official developer focus. "
                "Vapi enables developers to orchestrate low-latency voice AI agents across "
                "speech-to-text, LLM reasoning, and text-to-speech providers with WebRTC and SIP telephony. "
                "Built-in interruption handling and turn-taking pipelines help teams reduce conversational lag."
            ),
        },
        {
            "source_id": "src_elevenlabs_blog",
            "source_name": "ElevenLabs Blog (Official Site)",
            "title": "[Sample Demo] ElevenLabs conversational TTS and multilingual voice synthesis",
            "url": "https://elevenlabs.io/blog?demo=conversational-tts",
            "published_at": now - timedelta(hours=14),
            "raw_text": (
                "Illustrative demonstration record referencing ElevenLabs' official product area. "
                "ElevenLabs focuses on low-latency neural text-to-speech, voice cloning, and "
                "conversational AI agents supporting multilingual speech generation via streaming APIs. "
                "Enterprise teams evaluate voice naturalness alongside streaming time-to-first-byte."
            ),
        },
        {
            "source_id": "src_sarvam_site",
            "source_name": "Sarvam AI Official Site",
            "title": "[Sample Demo] Sarvam AI Indic-language STT and TTS infrastructure for enterprise voice",
            "url": "https://www.sarvam.ai/?demo=indic-voice-stack",
            "published_at": now - timedelta(days=1, hours=4),
            "raw_text": (
                "Illustrative demonstration record referencing Sarvam AI's documented focus on India. "
                "Sarvam AI develops multilingual Indic speech recognition and text-to-speech APIs "
                "designed for enterprise voice assistants handling code-mixed Hindi and regional languages. "
                "Strong regional accent accuracy is critical for high-volume Indian customer support."
            ),
        },
        {
            "source_id": "src_bolna_site",
            "source_name": "Bolna Official Site",
            "title": "[Sample Demo] Bolna expands enterprise telephony voice agent workflows in India",
            "url": "https://www.bolna.ai/?demo=telephony-workflows",
            "published_at": now - timedelta(days=2),
            "raw_text": (
                "Illustrative demonstration record referencing Bolna's voice agent business positioning. "
                "Bolna focuses on commercial voice agent partnerships and enterprise customer deployments "
                "for Indian telephony, regional language support, and automated outbound calling. "
                "Pricing transparency and call completion reliability drive enterprise adoption."
            ),
        },
        {
            "source_id": "src_retell_blog",
            "source_name": "Retell AI Blog (Official Site)",
            "title": "[Sample Demo] Retell AI enterprise pricing packaging and SOC 2 compliance positioning",
            "url": "https://www.retellai.com/blog?demo=enterprise-packaging",
            "published_at": now - timedelta(days=3),
            "raw_text": (
                "Illustrative demonstration record covering Retell AI's business and compliance focus. "
                "Retell AI provides enterprise voice agent pricing tiers, SIP trunking integrations, "
                "and compliance readiness such as HIPAA and SOC 2 workflows for regulated customer support."
            ),
        },
    ]

    for item in demo_items:
        process_and_store_article(
            db,
            ProcessArticleRequest(
                title=item["title"],
                url=item["url"],
                raw_text=item["raw_text"],
                source_name=item["source_name"],
                published_at=item["published_at"],
                data_origin=DataOrigin.SAMPLE_DEMO,
            ),
            source_id=item["source_id"],
        )

    # Add one explicit CONFLICTING demonstration event to showcase contradiction detection
    _seed_conflicting_demo_event(db, now)


def _seed_conflicting_demo_event(db: Session, now: datetime) -> None:
    """Create one illustrative conflicting-evidence event for the Review Queue demo."""
    art_a = Article(
        id="art_demo_conflict_a",
        source_id="src_techcrunch_rss",
        title="[Sample Demo] Bland AI & Synthflow AI third-party latency comparison (Source A)",
        canonical_url="https://www.bland.ai/?demo=latency-claim-a",
        published_at=now - timedelta(days=2, hours=6),
        discovered_at=now,
        extracted_text=(
            "Illustrative demonstration comparison snippet A: Community benchmark discussion "
            "reported typical end-to-end voice agent turn latency around 450ms over PSTN telephony."
        ),
        content_hash=compute_content_hash("demo_conflict_a_450ms"),
        language="en",
        collection_status="extracted",
        data_origin=DataOrigin.SAMPLE_DEMO.value,
    )
    art_b = Article(
        id="art_demo_conflict_b",
        source_id="src_techcrunch_rss",
        title="[Sample Demo] Bland AI & Synthflow AI third-party latency comparison (Source B)",
        canonical_url="https://synthflow.ai/?demo=latency-claim-b",
        published_at=now - timedelta(days=2, hours=2),
        discovered_at=now,
        extracted_text=(
            "Illustrative demonstration comparison snippet B: An independent developer thread "
            "reported higher end-to-end PSTN latency around 900ms under regional carrier routing."
        ),
        content_hash=compute_content_hash("demo_conflict_b_900ms"),
        language="en",
        collection_status="extracted",
        data_origin=DataOrigin.SAMPLE_DEMO.value,
    )
    db.add_all([art_a, art_b])
    db.flush()

    event = IntelligenceEvent(
        id="evt_demo_conflicting_latency",
        title="[Sample Demo] Conflicting third-party PSTN latency reports for Bland AI & Synthflow AI",
        description=(
            "Two illustrative demonstration sources report differing end-to-end PSTN telephony "
            "latency figures (450ms vs 900ms), demonstrating how the verification engine surfaces "
            "contradictions rather than silently picking one number."
        ),
        why_it_matters=(
            "Demonstrates evidence-based skepticism: latency benchmarks vary heavily by telephony "
            "routing, STT/TTS pairing, and region, requiring analyst review."
        ),
        primary_company_id="comp_bland",
        related_companies=["Synthflow AI"],
        event_type="technical",
        category="latency_infra",
        technology_tags=["Real-Time Audio", "Telephony / SIP", "Voice Agents"],
        event_date=now - timedelta(days=2),
        discovered_at=now,
        importance_score=74,
        verification_status=VerificationStatus.CONFLICTING.value,
        data_origin=DataOrigin.SAMPLE_DEMO.value,
    )
    db.add(event)
    db.flush()

    db.add_all(
        [
            EventSource(
                id="es_conflict_a",
                event_id=event.id,
                article_id=art_a.id,
                is_primary=True,
            ),
            EventSource(
                id="es_conflict_b",
                event_id=event.id,
                article_id=art_b.id,
                is_primary=False,
            ),
        ]
    )

    claim_a = Claim(
        id="clm_conflict_a",
        event_id=event.id,
        claim_text="Demonstration Source A reports typical PSTN voice agent latency around 450ms.",
        verification_status=VerificationStatus.CONFLICTING.value,
    )
    claim_b = Claim(
        id="clm_conflict_b",
        event_id=event.id,
        claim_text="Demonstration Source B reports PSTN latency around 900ms under regional carrier routing.",
        verification_status=VerificationStatus.CONFLICTING.value,
    )
    db.add_all([claim_a, claim_b])
    db.flush()

    db.add_all(
        [
            ClaimEvidence(
                id="evd_conflict_a",
                claim_id=claim_a.id,
                article_id=art_a.id,
                evidence_quote="reported typical end-to-end voice agent turn latency around 450ms over PSTN telephony.",
                source_location="extracted_text",
                supports_claim=True,
            ),
            ClaimEvidence(
                id="evd_conflict_b",
                claim_id=claim_b.id,
                article_id=art_b.id,
                evidence_quote="reported higher end-to-end PSTN latency around 900ms under regional carrier routing.",
                source_location="extracted_text",
                supports_claim=False,
            ),
        ]
    )

    status, score, factors, explanation = evaluate_verification(
        reliability_tier=3,
        source_count=2,
        total_claims=2,
        supported_claims_with_quotes=2,
        has_contradiction=True,
        data_origin=DataOrigin.SAMPLE_DEMO,
    )
    db.add(
        VerificationResult(
            id=f"ver_{uuid.uuid4().hex[:12]}",
            event_id=event.id,
            status=status.value,
            evidence_quality_score=score,
            factors=factors,
            explanation=explanation,
        )
    )
    db.add(
        AiAnalysis(
            id=f"ana_{uuid.uuid4().hex[:12]}",
            event_id=event.id,
            summary=event.description,
            why_it_matters=event.why_it_matters,
            technical_details=["Real-Time Audio", "Telephony / SIP"],
            business_details=[],
            model_name="deterministic-voice-extractor-v1",
            prompt_version="prototype-v1",
        )
    )
    db.commit()


def ensure_seed_data(db: Session) -> None:
    """Idempotently populate initial watchlist, source registry, and demo intelligence."""
    existing_company = db.scalar(select(Company).limit(1))
    if existing_company is not None:
        return

    for c in WATCHLIST_COMPANIES:
        db.add(Company(**c, is_active=True))
    db.flush()

    for s in INITIAL_SOURCES:
        db.add(Source(**s))
    db.commit()

    _seed_sample_demonstration_records(db)

    existing_report = db.scalar(select(Report).limit(1))
    if existing_report is None:
        generate_report(db, "daily")
        generate_report(db, "weekly")
