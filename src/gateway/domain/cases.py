"""The onboarding case and its process."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel

from artefacts.wallet_data import CustomerProfile, Identity
from gateway.domain.policy import Finding
from gateway.domain.state_machine import StateMachine


class CaseStatus(StrEnum):
    STARTED = "started"
    """A valid mandate was presented; nothing is known about the customer yet."""
    IDENTIFIED = "identified"
    """Identity data and customer profile were received from the wallet and accepted."""
    IN_REVIEW = "in_review"
    """Waiting for a decision of the back office."""
    CLEARED = "cleared"
    """All checks passed; the depot may be opened."""
    OPENED = "opened"
    REJECTED = "rejected"


class CaseEvent(StrEnum):
    IDENTITY_ACCEPTED = "identity_accepted"
    IDENTITY_REJECTED = "identity_rejected"
    CHECKS_PASSED = "checks_passed"
    REVIEW_REQUIRED = "review_required"
    REVIEW_APPROVED = "review_approved"
    REVIEW_REJECTED = "review_rejected"
    DEPOT_OPENED = "depot_opened"


CASE_PROCESS = StateMachine[CaseStatus, CaseEvent](
    {
        (CaseStatus.STARTED, CaseEvent.IDENTITY_ACCEPTED): CaseStatus.IDENTIFIED,
        (CaseStatus.STARTED, CaseEvent.IDENTITY_REJECTED): CaseStatus.REJECTED,
        (CaseStatus.IDENTIFIED, CaseEvent.CHECKS_PASSED): CaseStatus.CLEARED,
        (CaseStatus.IDENTIFIED, CaseEvent.REVIEW_REQUIRED): CaseStatus.IN_REVIEW,
        (CaseStatus.IN_REVIEW, CaseEvent.REVIEW_APPROVED): CaseStatus.CLEARED,
        (CaseStatus.IN_REVIEW, CaseEvent.REVIEW_REJECTED): CaseStatus.REJECTED,
        (CaseStatus.CLEARED, CaseEvent.DEPOT_OPENED): CaseStatus.OPENED,
    }
)


class AgentAction(StrEnum):
    """What an agent can ask for. Returned with every answer as the allowed next steps."""

    IDENTIFY = "identify"
    OPEN_DEPOT = "open_depot"
    PLACE_ORDER = "place_order"
    WAIT = "wait"


NEXT_ACTIONS: dict[CaseStatus, tuple[AgentAction, ...]] = {
    CaseStatus.STARTED: (AgentAction.IDENTIFY,),
    CaseStatus.IDENTIFIED: (AgentAction.WAIT,),
    CaseStatus.IN_REVIEW: (AgentAction.WAIT,),
    CaseStatus.CLEARED: (AgentAction.OPEN_DEPOT,),
    CaseStatus.OPENED: (AgentAction.PLACE_ORDER,),
    CaseStatus.REJECTED: (),
}


class Case(BaseModel):
    id: str
    status: CaseStatus
    mandate_id: str
    customer_id: str
    depot_model: str
    partner_bank_id: str | None = None
    identity: Identity | None = None
    profile: CustomerProfile | None = None
    depot_number: str | None = None
    findings: tuple[Finding, ...] = ()
    """Rules that applied in the last decision on this case."""
    created_at: datetime
    updated_at: datetime
