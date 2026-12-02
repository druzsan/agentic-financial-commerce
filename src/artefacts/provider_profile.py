"""The provider profile and the register entry it is checked against.

A provider describes itself in a signed profile. An agent accepts the profile only if the
signature matches the key the trust register holds for this provider. The register stands for
the assumed state of 2030: one list that links licence, name, domain and key.
"""

from datetime import datetime, timedelta
from enum import StrEnum

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import BaseModel, ConfigDict

from artefacts.tokens import KeyResolver, sign, to_timestamp, verify

PROFILE_TYPE = "provider-profile+jwt"
PROFILE_LIFETIME = timedelta(hours=24)


class LicenceStatus(StrEnum):
    ACTIVE = "active"
    WARNING = "warning"
    """The supervisor has published a warning about this company."""
    WITHDRAWN = "withdrawn"


class RegisterEntry(BaseModel):
    """What the trust register knows about a provider."""

    model_config = ConfigDict(frozen=True)

    provider_id: str
    name: str
    licence_scope: frozenset[str]
    status: LicenceStatus
    domain: str
    """Base address of the provider's agent endpoints."""
    public_key: str


class ProviderProfile(BaseModel):
    """What a provider says about itself."""

    model_config = ConfigDict(frozen=True)

    provider_id: str
    name: str
    colour: str
    supervisor: str
    register_number: str
    public_endpoint: str
    transaction_endpoint: str


def issue_provider_profile(
    profile: ProviderProfile, provider_key: Ed25519PrivateKey, *, now: datetime
) -> str:
    claims = {
        "jti": f"{profile.provider_id}:{to_timestamp(now)}",
        "iat": to_timestamp(now),
        "exp": to_timestamp(now + PROFILE_LIFETIME),
        "profile": profile.model_dump(mode="json"),
    }
    return sign(claims, provider_key, key_id=profile.provider_id, token_type=PROFILE_TYPE)


def verify_provider_profile(
    token: str, *, resolve_key: KeyResolver, now: datetime
) -> ProviderProfile:
    """Check the signature against a key from the register and return the profile."""
    claims = verify(token, token_type=PROFILE_TYPE, resolve_key=resolve_key, now=now)
    return ProviderProfile.model_validate(claims["profile"])
