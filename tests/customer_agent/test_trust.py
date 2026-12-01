"""Provider verification: what an agent accepts and what it discards."""

from datetime import UTC, datetime
from typing import Any

import pytest

from artefacts.keys import generate_private_key, public_key_to_text
from artefacts.provider_profile import (
    LicenceStatus,
    ProviderProfile,
    RegisterEntry,
    issue_provider_profile,
)
from customer_agent.trust import Listing, NotTrusted, check

NOW = datetime(2030, 3, 1, tzinfo=UTC)
BLAU_KEY = generate_private_key()
BLAU = "http://gateway-blau:8000"

ENTRY = RegisterEntry(
    provider_id="BLAU",
    name="Blau Invest",
    licence_scope=frozenset({"depot_business"}),
    status=LicenceStatus.ACTIVE,
    domain=BLAU,
    public_key=public_key_to_text(BLAU_KEY.public_key()),
)
PROFILE = ProviderProfile(
    provider_id="BLAU",
    name="Blau Invest",
    colour="#1f4e9c",
    supervisor="BaFin",
    register_number="DEMO-100001",
    public_endpoint=f"{BLAU}/public/mcp",
    transaction_endpoint=f"{BLAU}/transactions/mcp",
)
GENUINE: dict[str, Any] = {
    "profile": PROFILE.model_dump(mode="json"),
    "token": issue_provider_profile(PROFILE, BLAU_KEY, now=NOW),
}
REAL_LISTING = Listing(name="Blau Invest", endpoint=f"{BLAU}/public/mcp")
FAKE_LISTING = Listing(name="Blau Invest Depot", endpoint="http://lookalike:8000/public/mcp")


def test_the_real_provider_is_accepted() -> None:
    assert check(REAL_LISTING, GENUINE, ENTRY, NOW).profile == PROFILE


def test_a_copied_profile_signed_with_another_key_is_discarded() -> None:
    copied = GENUINE | {"token": issue_provider_profile(PROFILE, generate_private_key(), now=NOW)}
    with pytest.raises(NotTrusted, match="Signatur"):
        check(FAKE_LISTING, copied, ENTRY, NOW)


def test_the_genuine_profile_replayed_from_another_address_is_discarded() -> None:
    with pytest.raises(NotTrusted, match="Domain"):
        check(FAKE_LISTING, GENUINE, ENTRY, NOW)


def test_a_signed_profile_that_points_to_another_domain_is_discarded() -> None:
    redirected = PROFILE.model_copy(update={"transaction_endpoint": "http://elsewhere/mcp"})
    served = {
        "profile": redirected.model_dump(mode="json"),
        "token": issue_provider_profile(redirected, BLAU_KEY, now=NOW),
    }
    with pytest.raises(NotTrusted, match="Domain"):
        check(REAL_LISTING, served, ENTRY, NOW)


def test_a_company_that_is_not_registered_is_discarded() -> None:
    with pytest.raises(NotTrusted, match="Register"):
        check(REAL_LISTING, GENUINE, None, NOW)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"status": LicenceStatus.WITHDRAWN}, "nicht aktiv"),
        ({"status": LicenceStatus.WARNING}, "nicht aktiv"),
        ({"licence_scope": frozenset({"brokerage"})}, "Depotgeschäft"),
    ],
)
def test_a_missing_or_inactive_licence_is_discarded(changes: dict[str, Any], reason: str) -> None:
    with pytest.raises(NotTrusted, match=reason):
        check(REAL_LISTING, GENUINE, ENTRY.model_copy(update=changes), NOW)
