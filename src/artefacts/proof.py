"""The agent proof: shows that a request comes from the agent named in the mandate.

A mandate alone could be copied. The proof is a short-lived token signed with the agent's own
key, valid for one provider and usable once.
"""

from datetime import datetime, timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from pydantic import BaseModel, ConfigDict

from artefacts.keys import public_key_from_text, public_key_to_text
from artefacts.mandate import Mandate
from artefacts.tokens import (
    ArtefactError,
    ArtefactErrorCode,
    from_timestamp,
    sign,
    to_timestamp,
    verify,
)

PROOF_TYPE = "agent-proof+jwt"
DEFAULT_LIFETIME = timedelta(seconds=60)


class AgentProof(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    mandate_id: str
    audience: str
    expires_at: datetime


def issue_agent_proof(
    *,
    proof_id: str,
    mandate_id: str,
    audience: str,
    agent_key: Ed25519PrivateKey,
    now: datetime,
    lifetime: timedelta = DEFAULT_LIFETIME,
) -> str:
    claims = {
        "jti": proof_id,
        "aud": audience,
        "iat": to_timestamp(now),
        "exp": to_timestamp(now + lifetime),
        "mandate_id": mandate_id,
    }
    key_id = public_key_to_text(agent_key.public_key())
    return sign(claims, agent_key, key_id=key_id, token_type=PROOF_TYPE)


def verify_agent_proof(token: str, *, mandate: Mandate, audience: str, now: datetime) -> AgentProof:
    """Accept only a proof signed with the key the mandate names, for this provider."""

    def only_the_mandated_key(key_id: str) -> Ed25519PublicKey | None:
        return public_key_from_text(key_id) if key_id == mandate.agent_key else None

    claims = verify(token, token_type=PROOF_TYPE, resolve_key=only_the_mandated_key, now=now)
    if claims.get("aud") != audience:
        raise ArtefactError(ArtefactErrorCode.WRONG_AUDIENCE)
    if claims.get("mandate_id") != mandate.id:
        raise ArtefactError(ArtefactErrorCode.MISMATCH, "proof belongs to another mandate")
    return AgentProof(
        id=claims["jti"],
        mandate_id=mandate.id,
        audience=audience,
        expires_at=from_timestamp(claims["exp"]),
    )
