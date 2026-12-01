"""Who is asking, and with which authority.

The provider authenticates the customer through the mandate and only recognises the agent.
Every request of an agent carries the mandate and a fresh proof that it holds the agent key
named in it.
"""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from artefacts.mandate import Mandate, verify_mandate
from artefacts.proof import verify_agent_proof
from artefacts.tokens import ArtefactError, KeyResolver
from gateway.application.errors import AccessDenied, DenialReason
from gateway.domain.audit import Actor
from gateway.ports import AuditLog, Clock, OneTimeValues, Wallet

SECURITY_SUBJECT = "security"
"""Audit subject for refused requests that belong to no case."""


class AgentCredentials(BaseModel):
    model_config = ConfigDict(frozen=True)

    mandate_token: str
    proof_token: str


@dataclass(frozen=True)
class Authorizer:
    provider_id: str
    trusted_wallet_keys: KeyResolver
    wallet: Wallet
    one_time_values: OneTimeValues
    audit: AuditLog
    clock: Clock

    async def authorize(self, credentials: AgentCredentials) -> Mandate:
        """Return the mandate if the request is genuine, otherwise refuse and record it."""
        try:
            return await self._check(credentials)
        except AccessDenied as denied:
            await self.audit.append(
                SECURITY_SUBJECT, "access_denied", Actor.AGENT, {"reason": denied.reason.value}
            )
            raise

    async def _check(self, credentials: AgentCredentials) -> Mandate:
        now = self.clock()
        try:
            mandate = verify_mandate(
                credentials.mandate_token, resolve_key=self.trusted_wallet_keys, now=now
            )
        except ArtefactError as error:
            raise AccessDenied(DenialReason.INVALID_MANDATE, error.code.value) from error

        try:
            proof = verify_agent_proof(
                credentials.proof_token, mandate=mandate, audience=self.provider_id, now=now
            )
        except ArtefactError as error:
            raise AccessDenied(DenialReason.INVALID_PROOF, error.code.value) from error

        if not await self.one_time_values.use_once(proof.id, proof.expires_at):
            raise AccessDenied(DenialReason.ALREADY_USED, "proof was used before")
        if mandate.providers is not None and self.provider_id not in mandate.providers:
            raise AccessDenied(DenialReason.PROVIDER_NOT_IN_SCOPE)
        if await self.wallet.is_revoked(mandate.id):
            raise AccessDenied(DenialReason.MANDATE_REVOKED)
        return mandate
