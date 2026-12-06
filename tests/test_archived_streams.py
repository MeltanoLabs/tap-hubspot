"""Archived records are an opt-in, separately paginated export."""

# ruff: noqa: S101

import json
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import requests

from tap_hubspot.tap import TapHubspot


def make_tap(config: dict) -> TapHubspot:
    """Instantiate a tap without eagerly discovering live schemas."""
    # Test explicit discovery and pagination without discovering every live schema.
    with patch.object(TapHubspot, "setup_mapper"):
        return TapHubspot(config=config)


def test_archived_contacts_are_opt_in() -> None:
    """Keep active streams intact and discover each archived stream once."""
    config = {"access_token": "example"}
    assert "contacts_archived" not in {
        stream.name for stream in make_tap(config).discover_streams()
    }

    config["archived_object_types"] = ["contacts", "contacts"]
    streams = make_tap(config).discover_streams()
    assert [stream.name for stream in streams].count("contacts_archived") == 1
    assert (
        next(
            stream for stream in streams if stream.name == "contacts"
        ).replication_method
        == "INCREMENTAL"
    )


def test_archived_contacts_use_object_properties_and_follow_cursor() -> None:
    """Use the CRM object name for properties and the archived list cursor."""
    config = {"access_token": "example", "archived_object_types": ["contacts"]}
    tap = make_tap(config)
    stream = next(
        stream
        for stream in tap.discover_streams()
        if stream.name == "contacts_archived"
    )
    seen = []

    def send(request: requests.PreparedRequest, **kwargs: object) -> requests.Response:  # noqa: ARG001
        url = urlsplit(request.url)
        params = parse_qs(url.query)
        seen.append((url.path, params, request.method))
        if url.path == "/crm/v3/properties/contacts":
            payload = {"results": [{"name": "firstname", "type": "string"}]}
        else:
            record = {
                "id": "2" if "after" in params else "1",
                "archived": True,
                "archivedAt": "2025-01-01T00:00:00Z",
                "properties": {"firstname": "A"},
            }
            payload = {"results": [record]}
            if "after" not in params:
                payload["paging"] = {"next": {"after": "cursor"}}
        response = requests.Response()
        response.status_code = 200
        response.request = request
        response.url = request.url
        response._content = json.dumps(payload).encode()  # noqa: SLF001
        return response

    with patch("requests.Session.send", side_effect=send):
        assert "archivedAt" in stream.schema["properties"]
        assert [row["id"] for row in stream.get_records(None)] == ["1", "2"]

    assert [path for path, _, _ in seen] == [
        "/crm/v3/properties/contacts",
        "/crm/v3/objects/contacts",
        "/crm/v3/objects/contacts",
    ]
    assert all(method == "GET" for _, _, method in seen)
    for _, params, _ in seen[1:]:
        assert params["archived"] == ["true"]
        assert params["properties"] == ["firstname"]
    assert seen[-1][1]["after"] == ["cursor"]
