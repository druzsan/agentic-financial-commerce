"""Signed tokens: JWTs with Ed25519 signatures.

Every artefact (mandate, agent proof, confirmation) uses this one format. The current time is
always passed in, so that verification is deterministic and testable.
"""

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ALGORITHM = "EdDSA"

type KeyResolver = Callable[[str], Ed25519PublicKey | None]
"""Maps a key id to a trusted public key, or to None if the key is not trusted."""


class ArtefactErrorCode(StrEnum):
    MALFORMED = "malformed"
    WRONG_TYPE = "wrong_type"
    UNKNOWN_KEY = "unknown_key"
    BAD_SIGNATURE = "bad_signature"
    EXPIRED = "expired"
    WRONG_AUDIENCE = "wrong_audience"
    MISMATCH = "mismatch"


class ArtefactError(Exception):
    """An artefact could not be accepted. The code says why."""

    def __init__(self, code: ArtefactErrorCode, detail: str = "") -> None:
        super().__init__(f"{code.value}: {detail}" if detail else code.value)
        self.code = code


def to_timestamp(moment: datetime) -> int:
    return int(moment.timestamp())


def from_timestamp(seconds: int) -> datetime:
    return datetime.fromtimestamp(seconds, UTC)


def sign(
    claims: Mapping[str, Any], private_key: Ed25519PrivateKey, *, key_id: str, token_type: str
) -> str:
    return jwt.encode(
        dict(claims), private_key, algorithm=ALGORITHM, headers={"kid": key_id, "typ": token_type}
    )


def verify(
    token: str, *, token_type: str, resolve_key: KeyResolver, now: datetime
) -> dict[str, Any]:
    """Check type, signature and expiry of a token and return its claims."""
    try:
        header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as error:
        raise ArtefactError(ArtefactErrorCode.MALFORMED, str(error)) from error

    if header.get("typ") != token_type:
        raise ArtefactError(ArtefactErrorCode.WRONG_TYPE, f"expected {token_type}")

    key = resolve_key(str(header.get("kid", "")))
    if key is None:
        raise ArtefactError(ArtefactErrorCode.UNKNOWN_KEY)

    try:
        claims: dict[str, Any] = jwt.decode(
            token,
            key,
            algorithms=[ALGORITHM],
            options={
                "require": ["jti", "iat", "exp"],
                # Time is checked below against the injected clock, not the system clock.
                "verify_exp": False,
                "verify_iat": False,
                "verify_aud": False,
            },
        )
    except jwt.InvalidSignatureError as error:
        raise ArtefactError(ArtefactErrorCode.BAD_SIGNATURE) from error
    except jwt.InvalidTokenError as error:
        raise ArtefactError(ArtefactErrorCode.MALFORMED, str(error)) from error

    if now >= from_timestamp(int(claims["exp"])):
        raise ArtefactError(ArtefactErrorCode.EXPIRED)
    return claims
