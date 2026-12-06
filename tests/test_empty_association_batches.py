"""Offline coverage for empty association partitions."""

from unittest.mock import Mock

import pytest
from requests import Response

from tap_hubspot.client import AssociationsStream, IdOnlyObjectStream
from tap_hubspot.tap import TapHubspot


@pytest.mark.parametrize(("records", "requests"), [([], 0), ([{"id": "1"}], 1)])
def test_association_requests_need_source_records(
    monkeypatch: pytest.MonkeyPatch,
    records: list[dict],
    requests: int,
) -> None:
    """Do not send an empty batch when an object type has no records."""
    monkeypatch.setattr(
        TapHubspot,
        "discover_streams",
        lambda tap: [AssociationsStream(tap, "contacts", "companies")],
    )
    monkeypatch.setattr(IdOnlyObjectStream, "get_records", lambda *_: iter(records))
    tap = TapHubspot(config={"access_token": "test-token"})
    stream = tap.streams["contacts_companies_associations"]
    response = Mock(spec=Response, status_code=200)
    response.json.return_value = {"results": []}
    request = Mock(return_value=response)
    monkeypatch.setattr(stream, "_request", request)

    stream.sync()

    assert request.call_count == requests  # noqa: S101
