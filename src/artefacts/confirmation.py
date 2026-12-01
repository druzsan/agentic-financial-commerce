"""The confirmation: the customer approves exactly one act.

Used whenever an act is not covered by a mandate. It is bound to the content the customer saw
through a hash, so an agent cannot change the content afterwards or reuse the approval.
"""

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import BaseModel, ConfigDict

from artefacts.tokens import KeyResolver, from_timestamp, sign, to_timestamp, verify

CONFIRMATION_TYPE = "confirmation+jwt"


class Confirmation(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    customer_id: str
    subject_id: str
    """Identifier of what is confirmed, for example an order."""
    content_hash: str
    expires_at: datetime


def content_hash(content: Mapping[str, object]) -> str:
    """Hash a content description in a canonical form, independent of key order."""
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def issue_confirmation(
    *,
    confirmation_id: str,
    customer_id: str,
    subject_id: str,
    content_hash: str,
    wallet_key: Ed25519PrivateKey,
    key_id: str,
    now: datetime,
    expires_at: datetime,
) -> str:
    claims = {
        "jti": confirmation_id,
        "sub": customer_id,
        "iat": to_timestamp(now),
        "exp": to_timestamp(expires_at),
        "subject_id": subject_id,
        "content_hash": content_hash,
    }
    return sign(claims, wallet_key, key_id=key_id, token_type=CONFIRMATION_TYPE)


def verify_confirmation(token: str, *, resolve_key: KeyResolver, now: datetime) -> Confirmation:
    """Check signature and expiry. Whether it matches the act is checked by the provider."""
    claims = verify(token, token_type=CONFIRMATION_TYPE, resolve_key=resolve_key, now=now)
    return Confirmation(
        id=claims["jti"],
        customer_id=claims["sub"],
        subject_id=claims["subject_id"],
        content_hash=claims["content_hash"],
        expires_at=from_timestamp(claims["exp"]),
    )
