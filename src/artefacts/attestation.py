"""The attestation: a provider vouches for a piece of data.

Used for data an agent shows to a customer under the provider's name, such as a simulation
result. The token carries a hash of the data; an agent can check with the key from the trust
register that the data comes from the provider and was not changed.
"""

from collections.abc import Mapping
from datetime import datetime, timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from artefacts.confirmation import content_hash
from artefacts.tokens import (
    ArtefactError,
    ArtefactErrorCode,
    KeyResolver,
    sign,
    to_timestamp,
    verify,
)

ATTESTATION_TYPE = "attestation+jwt"
ATTESTATION_LIFETIME = timedelta(hours=24)


def issue_attestation(
    content: Mapping[str, object],
    *,
    issuer_id: str,
    issuer_key: Ed25519PrivateKey,
    now: datetime,
) -> str:
    digest = content_hash(content)
    claims = {
        "jti": f"{issuer_id}:{digest[:16]}:{to_timestamp(now)}",
        "iss": issuer_id,
        "iat": to_timestamp(now),
        "exp": to_timestamp(now + ATTESTATION_LIFETIME),
        "content_hash": digest,
    }
    return sign(claims, issuer_key, key_id=issuer_id, token_type=ATTESTATION_TYPE)


def verify_attestation(
    token: str, content: Mapping[str, object], *, resolve_key: KeyResolver, now: datetime
) -> None:
    """Raise unless the token is genuine and matches exactly this content."""
    claims = verify(token, token_type=ATTESTATION_TYPE, resolve_key=resolve_key, now=now)
    if claims.get("content_hash") != content_hash(content):
        raise ArtefactError(ArtefactErrorCode.MISMATCH, "content differs from what was attested")
