from app.api.v1.router import get_api_status, get_settings_summary
from app.main import health_check


def test_health_endpoint_returns_ok() -> None:
    payload = health_check()
    assert payload.status == "ok"
    assert payload.version == "0.1.0"
    assert payload.environment


def test_api_v1_status_returns_ready() -> None:
    assert get_api_status() == {"api": "v1", "status": "ready"}


def test_settings_summary_masks_secrets() -> None:
    summary = get_settings_summary()
    assert "llm_api_key" not in summary
    assert summary["email_notifications"] == "Excluded by project scope (dashboard-only reports)"
