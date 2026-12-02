"""What an agent gets to see, and what the back office gets to see.

Views for agents contain status, allowed next steps and explanations, but no personal data.
Reasons for a manual review are not disclosed to the agent; it only learns that the case is
being reviewed.
"""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from gateway.domain.cases import NEXT_ACTIONS, AgentAction, Case, CaseStatus
from gateway.domain.orders import Order, OrderSide, OrderStatus
from gateway.domain.policy import Finding, Outcome

REVIEW_NOTE = "Ihr Antrag wird geprüft. Sie erhalten eine Nachricht, sobald die Prüfung endet."
REJECTION_NOTE = "Ihr Antrag kann leider nicht angenommen werden."


def euro(amount: Decimal) -> str:
    """Format an amount the German way, for example ``900,00 €``."""
    return f"{amount:.2f}".replace(".", ",") + " €"


class CaseView(BaseModel):
    model_config = ConfigDict(frozen=True)

    case_id: str
    status: CaseStatus
    next_actions: tuple[AgentAction, ...]
    notes: tuple[str, ...]
    """Explanations the agent may pass on to the customer, in German."""
    depot_number: str | None


class OrderView(BaseModel):
    model_config = ConfigDict(frozen=True)

    order_id: str
    status: OrderStatus
    isin: str
    side: OrderSide
    amount: Decimal
    reasons: tuple[str, ...]
    """Why the customer has to confirm, in German."""
    content_hash: str | None
    """Set while the order waits for the customer: what the confirmation must be bound to."""


class ReviewItem(BaseModel):
    """A case as the back office sees it, with the customer's data and the reasons."""

    model_config = ConfigDict(frozen=True)

    case_id: str
    status: CaseStatus
    customer_name: str
    birth_date: date | None
    findings: tuple[Finding, ...]


def _notes(case: Case) -> tuple[str, ...]:
    if case.status is CaseStatus.IN_REVIEW:
        return (REVIEW_NOTE,)
    if case.status is CaseStatus.REJECTED:
        stated = tuple(f.message for f in case.findings if f.outcome is Outcome.REJECT)
        return stated or (REJECTION_NOTE,)
    return ()


def case_view(case: Case) -> CaseView:
    return CaseView(
        case_id=case.id,
        status=case.status,
        next_actions=NEXT_ACTIONS[case.status],
        notes=_notes(case),
        depot_number=case.depot_number,
    )


def order_view(order: Order) -> OrderView:
    waiting = order.status is OrderStatus.AWAITING_CUSTOMER
    return OrderView(
        order_id=order.id,
        status=order.status,
        isin=order.isin,
        side=order.side,
        amount=order.amount,
        reasons=tuple(finding.message for finding in order.findings),
        content_hash=order.content_hash() if waiting else None,
    )


def review_item(case: Case) -> ReviewItem:
    identity = case.identity
    return ReviewItem(
        case_id=case.id,
        status=case.status,
        customer_name=f"{identity.given_name} {identity.family_name}" if identity else "",
        birth_date=identity.birth_date if identity else None,
        findings=case.findings,
    )
