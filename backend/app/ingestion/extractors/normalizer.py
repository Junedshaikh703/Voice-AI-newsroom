import hashlib
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import trafilatura
from bs4 import BeautifulSoup

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ref",
}


def normalize_url(url: str) -> str:
    """Strip tracking query parameters and normalize URL formatting."""
    parsed = urlparse(url.strip())
    clean_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in TRACKING_PARAMS
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (
            parsed.scheme.lower() or "https",
            parsed.netloc.lower(),
            path,
            "",
            urlencode(clean_query),
            "",
        )
    )


def compute_content_hash(text: str) -> str:
    """Compute a stable SHA-256 hash over normalized text."""
    normalized = re.sub(r"\s+", " ", text.strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def extract_clean_text(raw_content: str) -> str:
    """Extract clean readable text from HTML or plain text."""
    stripped = raw_content.strip()
    if "<" in stripped and ">" in stripped:
        extracted = trafilatura.extract(stripped, include_comments=False, include_tables=False)
        if extracted and len(extracted.strip()) > 30:
            return re.sub(r"\s+", " ", extracted).strip()
        soup = BeautifulSoup(stripped, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return re.sub(r"\s+", " ", soup.get_text(" ")).strip()
    return re.sub(r"\s+", " ", stripped).strip()
