"""Trust before disclosure: verify a provider before the agent relies on anything it says.

Where an agent finds a provider (a directory, a search result, a link) is not trustworthy. What
counts is the trust register: the agent accepts an endpoint only if the profile it serves is
signed with the key registered for a licensed company, and only under the registered domain.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import BaseModel

from artefacts.attestation import verify_attestation
from artefacts.keys import public_key_from_text
from artefacts.provider_profile import (
    LicenceStatus,
    ProviderProfile,
    RegisterEntry,
    verify_provider_profile,
)
from artefacts.tokens import ArtefactError
from customer_agent.provider_client import call, connect

REQUIRED_LICENCE = "depot_business"


class NotTrusted(Exception):
    """Verification failed. Nothing from this source may be used or sent to it."""


class Listing(BaseModel):
    """An entry of a directory: a name someone gave and an address. Untrusted."""

    name: str
    endpoint: str


@dataclass(frozen=True)
class VerifiedProvider:
    entry: RegisterEntry
    profile: ProviderProfile

    def registered_key(self, key_id: str) -> Ed25519PublicKey | None:
        if key_id != self.entry.provider_id:
            return None
        return public_key_from_text(self.entry.public_key)


async def listings(directory_url: str) -> list[Listing]:
    async with httpx2.AsyncClient() as http:
        response = await http.get(f"{directory_url}/directory")
        response.raise_for_status()
    return [Listing.model_validate(entry) for entry in response.json()]


async def _register_entry(register_url: str, provider_id: str) -> RegisterEntry | None:
    async with httpx2.AsyncClient() as http:
        response = await http.get(f"{register_url}/register/providers/{provider_id}")
    return RegisterEntry.model_validate(response.json()) if response.is_success else None


async def verify(listing: Listing, register_url: str) -> VerifiedProvider:
    """Fetch what the listed endpoint says about itself and check it against the register."""
    async with connect(listing.endpoint) as client:
        served = await call(client, "get_provider_profile")
    entry = await _register_entry(register_url, str(served["profile"]["provider_id"]))
    return check(listing, served, entry, datetime.now(UTC))


def check(
    listing: Listing, served: dict[str, Any], entry: RegisterEntry | None, now: datetime
) -> VerifiedProvider:
    """Decide whether a served profile can be trusted.

    1. The company the endpoint claims to be is in the register.
    2. Its licence is active and covers depot business.
    3. The profile is signed with the key registered for that company.
    4. The endpoint, and the endpoints the profile names, are on the registered domain.
    """
    if entry is None:
        raise NotTrusted("nicht im Register eingetragen")
    if entry.status is not LicenceStatus.ACTIVE:
        raise NotTrusted(f"Erlaubnis ist nicht aktiv ({entry.status.value})")
    if REQUIRED_LICENCE not in entry.licence_scope:
        raise NotTrusted("keine Erlaubnis für das Depotgeschäft")

    provider = VerifiedProvider(entry, ProviderProfile.model_validate(served["profile"]))
    try:
        profile = verify_provider_profile(
            served["token"], resolve_key=provider.registered_key, now=now
        )
    except ArtefactError as error:
        raise NotTrusted(
            f"Signatur passt nicht zum registrierten Schlüssel von {entry.name}"
        ) from error

    addresses = (listing.endpoint, profile.public_endpoint, profile.transaction_endpoint)
    if not all(address.startswith(entry.domain) for address in addresses):
        raise NotTrusted(f"Adresse gehört nicht zur registrierten Domain von {entry.name}")
    return VerifiedProvider(entry, profile)


def verify_report(provider: VerifiedProvider, attested: dict[str, Any]) -> dict[str, Any]:
    """Return a report only if the provider's signature covers exactly this content."""
    try:
        verify_attestation(
            attested["attestation"],
            attested["report"],
            resolve_key=provider.registered_key,
            now=datetime.now(UTC),
        )
    except ArtefactError as error:
        raise NotTrusted(f"Angaben von {provider.entry.name} sind nicht signiert") from error
    report: dict[str, Any] = attested["report"]
    return report
