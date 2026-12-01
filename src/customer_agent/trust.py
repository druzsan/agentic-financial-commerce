"""Trust before disclosure: verify a provider before the agent uses its transactional tools."""

from datetime import UTC, datetime

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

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
    """The provider failed verification. No personal data may be sent to it."""


async def registered_providers(register_url: str) -> list[RegisterEntry]:
    async with httpx2.AsyncClient() as http:
        response = await http.get(f"{register_url}/register/providers")
        response.raise_for_status()
    return [RegisterEntry.model_validate(entry) for entry in response.json()]


async def verified_profile(entry: RegisterEntry) -> ProviderProfile:
    """Fetch the provider's signed profile and check it against the register entry.

    Four checks: licence is active, licence covers depot business, the profile is signed with
    the registered key, and the endpoints it names are on the registered domain.
    """
    if entry.status is not LicenceStatus.ACTIVE:
        raise NotTrusted(f"{entry.name}: licence status is {entry.status.value}")
    if REQUIRED_LICENCE not in entry.licence_scope:
        raise NotTrusted(f"{entry.name}: not licensed for depot business")

    async with connect(f"{entry.domain}/public/mcp") as client:
        signed = await call(client, "get_provider_profile")

    def registered_key(key_id: str) -> Ed25519PublicKey | None:
        return public_key_from_text(entry.public_key) if key_id == entry.provider_id else None

    try:
        profile = verify_provider_profile(
            signed["token"], resolve_key=registered_key, now=datetime.now(UTC)
        )
    except ArtefactError as error:
        raise NotTrusted(f"{entry.name}: profile signature refused ({error.code.value})") from error

    endpoints = (profile.public_endpoint, profile.transaction_endpoint)
    if profile.provider_id != entry.provider_id or not all(
        endpoint.startswith(entry.domain) for endpoint in endpoints
    ):
        raise NotTrusted(f"{entry.name}: profile does not match the register entry")
    return profile
