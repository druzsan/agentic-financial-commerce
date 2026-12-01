"""Orders and their process."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from artefacts.confirmation import content_hash
from artefacts.vocabulary import Operation
from gateway.domain.policy import Finding
from gateway.domain.state_machine import StateMachine


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"

    @property
    def operation(self) -> Operation:
        return Operation.BUY if self is OrderSide.BUY else Operation.SELL


class OrderStatus(StrEnum):
    PROPOSED = "proposed"
    AWAITING_CUSTOMER = "awaiting_customer"
    """The mandate does not cover the order; the customer has to confirm it."""
    EXECUTED = "executed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class OrderEvent(StrEnum):
    COVERED = "covered"
    """Inside the mandate and no warning: executed without the customer."""
    STEP_UP_REQUIRED = "step_up_required"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


ORDER_PROCESS = StateMachine[OrderStatus, OrderEvent](
    {
        (OrderStatus.PROPOSED, OrderEvent.COVERED): OrderStatus.EXECUTED,
        (OrderStatus.PROPOSED, OrderEvent.STEP_UP_REQUIRED): OrderStatus.AWAITING_CUSTOMER,
        (OrderStatus.PROPOSED, OrderEvent.REJECTED): OrderStatus.REJECTED,
        (OrderStatus.AWAITING_CUSTOMER, OrderEvent.CONFIRMED): OrderStatus.EXECUTED,
        (OrderStatus.AWAITING_CUSTOMER, OrderEvent.CANCELLED): OrderStatus.CANCELLED,
        # The agent repeats a waiting order, for example with a new mandate: it is checked again.
        (OrderStatus.AWAITING_CUSTOMER, OrderEvent.COVERED): OrderStatus.EXECUTED,
        (OrderStatus.AWAITING_CUSTOMER, OrderEvent.STEP_UP_REQUIRED): OrderStatus.AWAITING_CUSTOMER,
        (OrderStatus.AWAITING_CUSTOMER, OrderEvent.REJECTED): OrderStatus.REJECTED,
    }
)


class Order(BaseModel):
    id: str
    case_id: str
    mandate_id: str
    """The mandate the order was last checked against; its budget is the one that counts."""
    isin: str
    side: OrderSide
    amount: Decimal
    """Amount in euro."""
    status: OrderStatus
    findings: tuple[Finding, ...] = ()
    """Why the order needs the customer, if it does."""
    created_at: datetime
    updated_at: datetime

    def content_hash(self) -> str:
        """Hash of what the customer is shown and confirms, including the warnings."""
        return content_hash(
            {
                "order_id": self.id,
                "isin": self.isin,
                "side": self.side.value,
                "amount": str(self.amount),
                "acknowledged": sorted(finding.rule_id for finding in self.findings),
            }
        )


BUDGET_RELEVANT = (OrderStatus.AWAITING_CUSTOMER, OrderStatus.EXECUTED)
"""Orders in these states count against the budget of a mandate."""
