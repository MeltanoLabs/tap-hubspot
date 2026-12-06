"""Regression tests for the HubSpot Pipelines API migration."""

from unittest.mock import Mock

import pytest
from jsonschema import validate
from requests import Response

from tap_hubspot.streams import DealPipelineStream, TicketPipelineStream
from tap_hubspot.tap import TapHubspot


@pytest.mark.parametrize(
    ("stream_class", "object_type", "metadata"),
    [
        (DealPipelineStream, "deals", {"probability": "0.2"}),
        (TicketPipelineStream, "tickets", {"ticketState": "OPEN"}),
    ],
)
def test_pipeline_endpoint(
    stream_class: type[DealPipelineStream | TicketPipelineStream],
    object_type: str,
    metadata: dict[str, str],
) -> None:
    """Use the new endpoint and validate its mapped record against the catalog."""
    tap = TapHubspot(config={"access_token": "test-token"}, setup_mapper=False)
    stream = stream_class(tap)

    assert stream.get_url(None) == (
        f"https://api.hubapi.com/crm/pipelines/2026-09/{object_type}"
    )

    response = Mock(spec=Response)
    pipeline = {
        "id": "sales",
        "label": "Pipeline",
        "displayOrder": 1,
        "createdAt": "2025-01-01T00:00:00.123Z",
        "updatedAt": "2025-01-01T01:00:01+01:00",
        "archived": False,
    }
    response.json.return_value = {
        "results": [
            pipeline
            | {
                "stages": [
                    pipeline
                    | {
                        "id": "stage-one",
                        "archived": True,
                        "metadata": metadata,
                    },
                ],
            },
        ],
    }
    (record,) = stream.parse_response(response)
    validate(record, stream.schema)
    assert record == {
        "pipelineId": "sales",
        "label": "Pipeline",
        "displayOrder": 1,
        "active": True,
        "createdAt": 1735689600123,
        "updatedAt": 1735689601000,
        "stages": [
            {
                "stageId": "stage-one",
                "label": "Pipeline",
                "displayOrder": 1,
                "active": False,
                "createdAt": 1735689600123,
                "updatedAt": 1735689601000,
                "metadata": metadata,
            },
        ],
    }
