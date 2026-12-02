"""The mandate: what a customer authorises an agent to do, with explicit limits.

Signed in the wallet by the customer. A provider accepts an action of an agent only if a valid
mandate covers it.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import BaseModel, ConfigDict, ValidationError

from artefacts.tokens import (
    ArtefactError,
    ArtefactErrorCode,
    KeyResolver,
    from_timestamp,
    sign,
    to_timestamp,
    verify,
)
from artefacts.vocabulary import Operation, ProductClass

MANDATE_TYPE = "mandate+jwt"


class MandateScope(BaseModel):
    """The limits the customer sets. Everything outside needs the customer again."""

    model_config = ConfigDict(frozen=True)

    agent_key: str
    """Public key of the agent that may use the mandate."""
    operations: frozenset[Operation]
    providers: frozenset[str] | None
    """Identifiers of the providers in scope; None means any verified provider."""
    product_classes: frozenset[ProductClass]
    max_per_order: Decimal
    max_total: Decimal
    data_release: bool
    """Whether identity data and customer profile may be released to providers in scope."""


class Mandate(MandateScope):
    id: str
    customer_id: str
    issued_at: datetime
    valid_until: datetime


def issue_mandate(mandate: Mandate, wallet_key: Ed25519PrivateKey, *, key_id: str) -> str:
    scope = MandateScope.model_validate(mandate.model_dump())
    claims: dict[str, Any] = {
        "jti": mandate.id,
        "sub": mandate.customer_id,
        "iat": to_timestamp(mandate.issued_at),
        "exp": to_timestamp(mandate.valid_until),
        "mandate": scope.model_dump(mode="json"),
    }
    return sign(claims, wallet_key, key_id=key_id, token_type=MANDATE_TYPE)


def verify_mandate(token: str, *, resolve_key: KeyResolver, now: datetime) -> Mandate:
    """Check signature and validity period; the scope is checked by the provider's rules."""
    claims = verify(token, token_type=MANDATE_TYPE, resolve_key=resolve_key, now=now)
    try:
        scope = MandateScope.model_validate(claims["mandate"])
        return Mandate(
            **scope.model_dump(),
            id=claims["jti"],
            customer_id=claims["sub"],
            issued_at=from_timestamp(claims["iat"]),
            valid_until=from_timestamp(claims["exp"]),
        )
    except (KeyError, ValidationError) as error:
        raise ArtefactError(ArtefactErrorCode.MALFORMED, str(error)) from error
