"""What an agent gets to see.

Views contain status, allowed next steps and explanations, but no personal data. Reasons for a
manual review are not disclosed; the agent only learns that the case is being reviewed.
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from gateway.domain.cases import NEXT_ACTIONS, AgentAction, Case, CaseStatus
from gateway.domain.orders import Order, OrderSide, OrderStatus
from gateway.domain.policy import Decision, Outcome

REVIEW_NOTE = "Ihr Antrag wird geprüft. Sie erhalten eine Nachricht, sobald die Prüfung endet."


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


def notes_for_agent(decision: Decision) -> tuple[str, ...]:
    if decision.outcome is Outcome.MANUAL_REVIEW:
        return (REVIEW_NOTE,)
    return tuple(f.message for f in decision.findings if f.outcome is decision.outcome)


def case_view(case: Case, notes: tuple[str, ...] = ()) -> CaseView:
    return CaseView(
        case_id=case.id,
        status=case.status,
        next_actions=NEXT_ACTIONS[case.status],
        notes=notes,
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
