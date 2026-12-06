"""Offline tests for HubSpot authentication selection."""

# ruff: noqa: S101

import pytest
import requests
from singer_sdk.authenticators import BearerTokenAuthenticator

from tap_hubspot.auth import HubSpotOAuthAuthenticator
from tap_hubspot.streams import ContactStream
from tap_hubspot.tap import TapHubspot


@pytest.fixture(autouse=True)
def skip_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    """Avoid API requests for schemas when initializing the tap."""
    monkeypatch.setattr(TapHubspot, "discover_streams", lambda _: [])


@pytest.mark.parametrize("refresh_token", [None, ""])
def test_empty_refresh_token_uses_access_token(refresh_token: str | None) -> None:
    """Use the configured bearer token when the OAuth token is unset."""
    tap = TapHubspot(
        config={"access_token": "test-token", "refresh_token": refresh_token},
    )

    authenticator = ContactStream(tap).authenticator
    assert isinstance(authenticator, BearerTokenAuthenticator)
    request = requests.Request("GET", "https://api.hubapi.com/").prepare()
    assert authenticator(request).headers["Authorization"] == "Bearer test-token"


def test_nonempty_refresh_token_selects_oauth() -> None:
    """Keep OAuth precedence when both credentials are configured."""
    tap = TapHubspot(
        config={
            "access_token": "test-token",
            "client_id": "test-client",
            "client_secret": "test-secret",
            "refresh_token": "test-refresh",
        },
    )

    assert isinstance(ContactStream(tap).authenticator, HubSpotOAuthAuthenticator)
