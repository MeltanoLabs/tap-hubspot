"""Offline coverage for per-record association cursors."""

import json
from unittest.mock import Mock

import pytest
from requests import PreparedRequest, Response

from tap_hubspot.client import AssociationBatchPaginator, AssociationsStream
from tap_hubspot.tap import TapHubspot


def test_association_batch_follows_per_record_cursors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only repage unfinished records, including after an empty page."""
    monkeypatch.setattr(TapHubspot, "discover_streams", lambda _: [])
    tap = TapHubspot(config={"access_token": "test-token"})
    stream = AssociationsStream(tap, "contacts", "companies")
    association = {"category": "HUBSPOT_DEFINED", "typeId": 3}
    first = {"toObjectId": 2, "associationTypes": [association]}
    last = {"toObjectId": 9, "associationTypes": [association]}
    pages = iter(
        [
            [
                {
                    "from": {"id": "1"},
                    "to": [first],
                    "paging": {"next": {"after": "100"}},
                },
                {"from": {"id": "2"}, "to": []},
            ],
            [{"from": {"id": "1"}, "to": [], "paging": {"next": {"after": "200"}}}],
            [{"from": {"id": "1"}, "to": [last]}],
        ],
    )
    bodies = []

    def request(prepared: PreparedRequest, _context: dict) -> Response:
        bodies.append(json.loads(prepared.body))
        response = Mock(spec=Response, status_code=200)
        response.json.return_value = {"results": next(pages)}
        return response

    monkeypatch.setattr(stream, "_request", request)
    rows = list(stream.request_records({"ids": ["1", "2"]}))

    assert [row["to_id"] for row in rows] == ["2", "9"]  # noqa: S101
    assert bodies == [  # noqa: S101
        {"inputs": [{"id": "1"}, {"id": "2"}]},
        {"inputs": [{"id": "1", "after": "100"}]},
        {"inputs": [{"id": "1", "after": "200"}]},
    ]


def test_pagination_rejects_a_repeated_cursor_in_a_changing_batch() -> None:
    """Catch a stalled source record even if another record advances."""
    paginator = AssociationBatchPaginator()

    def response(cursor: str) -> Response:
        page = Mock(spec=Response)
        page.json.return_value = {
            "results": [
                {"from": {"id": "1"}, "paging": {"next": {"after": "100"}}},
                {"from": {"id": "2"}, "paging": {"next": {"after": cursor}}},
            ],
        }
        return page

    paginator.advance(response("100"))
    with pytest.raises(RuntimeError, match="Repeated HubSpot association cursor"):
        paginator.advance(response("200"))
