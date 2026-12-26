import uuid
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import feedparser
import httpx
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.ingestion.extractors.normalizer import extract_clean_text
from app.models.entities import CollectionRun, Source
from app.schemas.common import DataOrigin
from app.schemas.pipeline import ProcessArticleRequest
from app.workflows.pipeline import process_and_store_article

VOICE_RELEVANCE_TERMS = (
    "voice",
    "speech",
    "audio",
    "tts",
    "stt",
    "asr",
    "spoken",
    "conversational",
    "elevenlabs",
    "livekit",
    "vapi",
    "retell",
    "sarvam",
    "telephony",
    "real-time",
)


def _parse_entry_date(entry: object) -> datetime | None:
    published = getattr(entry, "published", None) or getattr(entry, "updated", None)
    if not published:
        return None
    try:
        dt = parsedate_to_datetime(str(published))
        return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        pass
    try:
        iso = str(published).replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def collect_from_source(
    db: Session,
    source: Source,
    *,
    max_items: int = 5,
) -> CollectionRun:
    """Fetch live items from an enabled RSS or API source and run the pipeline."""
    run = CollectionRun(
        id=f"run_{uuid.uuid4().hex[:12]}",
        source_id=source.id,
        status="running",
        started_at=utcnow(),
    )
    db.add(run)
    db.flush()

    target_url = source.feed_url or source.canonical_url
    if source.collection_method not in ("rss", "api") or not source.feed_url:
        run.status = "skipped"
        run.error_message = (
            f"Source '{source.name}' uses collection method '{source.collection_method}' "
            "without a configured RSS/API feed endpoint in the prototype."
        )
        run.finished_at = utcnow()
        db.commit()
        return run

    try:
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            response = client.get(
                target_url,
                headers={"User-Agent": "VoiceAIIntelligencePrototype/0.1"},
            )
            response.raise_for_status()
            feed = feedparser.parse(response.text)

        entries = list(getattr(feed, "entries", []))
        discovered = len(entries)
        saved = 0
        requires_topic_filter = "techcrunch" in target_url.lower()

        for entry in entries:
            if saved >= max_items:
                break
            title = str(getattr(entry, "title", "")).strip()
            link = str(getattr(entry, "link", "")).strip()
            raw_summary = (
                getattr(entry, "summary", None) or getattr(entry, "description", None) or title
            )
            clean_summary = extract_clean_text(str(raw_summary))
            if not title or not link:
                continue

            if requires_topic_filter:
                haystack = f"{title} {clean_summary}".lower()
                if not any(term in haystack for term in VOICE_RELEVANCE_TERMS):
                    continue

            if len(clean_summary) < 30:
                clean_summary = f"{title}. Published on {source.name} ({link})."
            if len(clean_summary) > 25000:
                clean_summary = clean_summary[:25000]

            result = process_and_store_article(
                db,
                ProcessArticleRequest(
                    title=title,
                    url=link,
                    raw_text=clean_summary,
                    source_name=source.name,
                    published_at=_parse_entry_date(entry),
                    data_origin=DataOrigin.REAL_COLLECTED,
                ),
                source_id=source.id,
                default_company_id=source.company_id,
            )
            if not result.deduplicated:
                saved += 1

        source.last_successful_fetch_at = utcnow()
        source.last_error = None
        run.status = "completed"
        run.articles_discovered = discovered
        run.articles_saved = saved
        run.finished_at = utcnow()
        db.commit()
        return run

    except Exception as exc:  # noqa: BLE001
        source.error_count += 1
        source.last_error = str(exc)[:500]
        run.status = "failed"
        run.error_message = str(exc)[:500]
        run.finished_at = utcnow()
        db.commit()
        return run
