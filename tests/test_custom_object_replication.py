"""Offline coverage for custom object replication modes."""

import pytest

from tap_hubspot.streams import CustomObjectSchemaStream, CustomObjectStream
from tap_hubspot.tap import TapHubspot


@pytest.mark.parametrize("timestamp_property", [None, "hs_lastmodifieddate"])
def test_custom_object_replication_matches_discovered_properties(
    monkeypatch: pytest.MonkeyPatch,
    timestamp_property: str | None,
) -> None:
    """Use incremental replication only when the object has its bookmark field."""
    monkeypatch.setattr(TapHubspot, "discover_streams", lambda _: [])
    properties = [{"name": "name", "type": "string"}]
    if timestamp_property:
        properties.append({"name": timestamp_property, "type": "datetime"})
    monkeypatch.setattr(
        CustomObjectSchemaStream,
        "get_records",
        lambda *_: iter(properties),
    )
    stream = CustomObjectStream(
        TapHubspot(config={"access_token": "test-token"}),
        "custom_objects",
    )
    stream.forced_replication_method = "INCREMENTAL"

    if timestamp_property:
        assert stream.replication_method == "INCREMENTAL"  # noqa: S101
        assert stream.replication_key == "hs_lastmodifieddate"  # noqa: S101
    else:
        assert stream.replication_method == "FULL_TABLE"  # noqa: S101
        assert stream.replication_key is None  # noqa: S101
