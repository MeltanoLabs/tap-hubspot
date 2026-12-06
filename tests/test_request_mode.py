"""Verify that search requests do not change later CRM listing requests."""

from unittest.mock import patch
from urllib.parse import urlsplit

from tap_hubspot.streams import ContactStream
from tap_hubspot.tap import TapHubspot


def test_search_request_does_not_change_subsequent_listing_request() -> None:
    """A reused stream can return to the listing endpoint."""
    with patch.object(TapHubspot, "setup_mapper"):
        tap = TapHubspot(config={"access_token": "example"})
    stream = ContactStream(tap)
    with (
        patch.object(ContactStream, "hs_properties", {}),
        patch.object(ContactStream, "replication_key_value", "2025-01-01T00:00:00Z"),
    ):
        search = stream.prepare_request(None, None)
    with (
        patch.object(ContactStream, "hs_properties", {}),
        patch.object(ContactStream, "replication_key_value", None),
    ):
        listing = stream.prepare_request(None, None)

    assert search.method == "POST"  # noqa: S101
    assert urlsplit(str(search.url)).path == "/crm/v3/objects/contacts/search"  # noqa: S101
    assert listing.method == "GET"  # noqa: S101
    assert urlsplit(str(listing.url)).path == "/crm/v3/objects/contacts"  # noqa: S101
