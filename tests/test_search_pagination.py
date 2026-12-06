"""Tests for HubSpot CRM search pagination."""

from unittest.mock import patch

from tap_hubspot.streams import ContactStream
from tap_hubspot.tap import TapHubspot


def test_search_requests_last_page_before_rolling_over() -> None:
    """The page starting at offset 9900 fits within the 10000-result cap."""
    with patch.object(TapHubspot, "setup_mapper"):
        tap = TapHubspot(config={"access_token": "example"})
    stream = ContactStream(tap)

    with (
        patch.object(ContactStream, "hs_properties", {}),
        patch.object(ContactStream, "replication_key_value", "2025-01-01T00:00:00Z"),
        patch.object(stream, "finalize_state_progress_markers") as finalize,
    ):
        last_page = stream.prepare_request_payload(None, 9900)
        finalize.assert_not_called()
        next_search = stream.prepare_request_payload(None, 10000)
        finalize.assert_called_once()

    assert last_page is not None  # noqa: S101
    assert last_page["after"] == 9900  # noqa: S101, PLR2004
    assert next_search is not None  # noqa: S101
    assert "after" not in next_search  # noqa: S101
