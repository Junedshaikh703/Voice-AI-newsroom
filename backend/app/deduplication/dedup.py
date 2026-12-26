import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Article, EventSource, IntelligenceEvent

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "with",
    "ai",
    "voice",
}


def tokenize_title(title: str) -> set[str]:
    """Tokenize title into meaningful lowercase terms for similarity checks."""
    tokens = set(re.findall(r"[a-z0-9]+", title.lower()))
    return {t for t in tokens if len(t) > 2 and t not in STOPWORDS}


def jaccard_similarity(left: set[str], right: set[str]) -> float:
    """Compute Jaccard similarity between two token sets."""
    if not left or not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union)


def find_matching_article(
    db: Session,
    canonical_url: str,
    content_hash: str,
) -> Article | None:
    """Find an existing article by canonical URL or identical content hash."""
    by_url = db.scalar(select(Article).where(Article.canonical_url == canonical_url))
    if by_url is not None:
        return by_url
    return db.scalar(select(Article).where(Article.content_hash == content_hash))


def find_matching_event(
    db: Session,
    title: str,
    primary_company_id: str | None,
    category: str,
) -> IntelligenceEvent | None:
    """Find an existing event when company, category, and title context align."""
    candidates = db.scalars(
        select(IntelligenceEvent)
        .where(IntelligenceEvent.primary_company_id == primary_company_id)
        .where(IntelligenceEvent.category == category)
    ).all()
    target_tokens = tokenize_title(title)
    for event in candidates:
        sim = jaccard_similarity(target_tokens, tokenize_title(event.title))
        if sim >= 0.6:
            return event
    return None


def get_event_for_article(db: Session, article_id: str) -> IntelligenceEvent | None:
    """Return the linked canonical event for an article, if any."""
    link = db.scalar(select(EventSource).where(EventSource.article_id == article_id))
    if link is None:
        return None
    return db.get(IntelligenceEvent, link.event_id)
