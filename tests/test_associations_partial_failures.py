"""Regression tests for errors in HubSpot association batches."""

from unittest.mock import Mock

import pytest
from requests import Response

from tap_hubspot.client import AssociationsStream


@pytest.mark.parametrize(
    "errors",
    [{"numErrors": 1}, {"errors": [{"category": "INTERNAL_ERROR"}]}],
)
def test_partial_association_batch_fails_before_yielding_rows(errors: dict) -> None:
    """Stop a partial batch before it emits any association rows."""
    association = {"category": "HUBSPOT_DEFINED", "typeId": 3}
    result = {
        "from": {"id": "1"},
        "to": [{"toObjectId": 2, "associationTypes": [association]}],
    }
    response = Mock(spec=Response, status_code=207)
    response.json.return_value = {"results": [result], **errors}
    stream = object.__new__(AssociationsStream)
    message = "HubSpot association batch read returned errors"

    with pytest.raises(RuntimeError, match=message):
        next(iter(stream.parse_response(response)))
