from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.ingestion.connectors.collector import collect_from_source
from app.models.entities import Source
from app.services.queries import list_events_filtered
from app.services.seed import ensure_seed_data

SAMPLE_ATOM_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>arXiv Query</title>
  <entry>
    <id>https://arxiv.org/abs/2601.00001</id>
    <published>2026-12-01T10:00:00Z</published>
    <title>Streaming Speech Language Models for Low-Latency Dialogue</title>
    <summary>We present a streaming speech-to-speech language model for real-time spoken dialogue with improved turn-taking latency.</summary>
    <link href="https://arxiv.org/abs/2601.00001" rel="alternate" type="text/html"/>
  </entry>
</feed>
"""


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite:///:memory:")
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    with TestingSession() as session:
        ensure_seed_data(session)
        yield session


def test_collect_from_source_parses_atom_and_marks_real_collected(db_session: Session) -> None:
    src = db_session.get(Source, "src_arxiv_speech")
    assert src is not None

    mock_response = MagicMock()
    mock_response.text = SAMPLE_ATOM_FEED
    mock_response.raise_for_status.return_value = None

    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.return_value = mock_response

    with patch("app.ingestion.connectors.collector.httpx.Client", return_value=mock_client):
        run = collect_from_source(db_session, src, max_items=3)

    assert run.status == "completed"
    assert run.articles_saved == 1
    real_events, total = list_events_filtered(db_session, data_origin="real_collected")
    assert total == 1
    assert real_events[0].primary_source_url == "https://arxiv.org/abs/2601.00001"


def test_collect_from_webpage_source_skips_gracefully(db_session: Session) -> None:
    src = db_session.get(Source, "src_vapi_blog")
    assert src is not None
    run = collect_from_source(db_session, src)
    assert run.status == "skipped"
    assert run.error_message is not None
