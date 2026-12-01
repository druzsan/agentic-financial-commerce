"""Buying and selling: the use cases around an order."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from artefacts.confirmation import verify_confirmation
from artefacts.tokens import ArtefactError, KeyResolver
from gateway.application.authorization import AgentCredentials, Authorizer
from gateway.application.errors import AccessDenied, DenialReason, NotFound, ProcessViolation
from gateway.application.views import OrderView, euro, order_view
from gateway.domain.audit import Actor
from gateway.domain.cases import Case, CaseStatus
from gateway.domain.orders import (
    BUDGET_RELEVANT,
    ORDER_PROCESS,
    Order,
    OrderEvent,
    OrderSide,
    OrderStatus,
)
from gateway.domain.policy import Outcome, evaluate
from gateway.domain.products import Product
from gateway.domain.rules import ORDER_RULES, OrderContext
from gateway.domain.state_machine import InvalidTransition
from gateway.ports import (
    AuditLog,
    CaseRepository,
    Clock,
    ConfirmationRequest,
    DepotSystem,
    IdFactory,
    OneTimeValues,
    OrderRepository,
    ProductCatalog,
    Wallet,
)

EVENT_FOR_OUTCOME = {
    Outcome.ALLOW: OrderEvent.COVERED,
    Outcome.CUSTOMER_STEP_UP: OrderEvent.STEP_UP_REQUIRED,
}


def describe(order: Order, product: Product | None = None) -> str:
    """One line a customer can read, for example on the approval screen of the wallet."""
    verb = "Kauf" if order.side is OrderSide.BUY else "Verkauf"
    what = f"{product.name} ({order.isin})" if product else order.isin
    return f"{verb} über {euro(order.amount)}: {what}"


@dataclass(frozen=True)
class OrderService:
    authorizer: Authorizer
    trusted_wallet_keys: KeyResolver
    cases: CaseRepository
    orders: OrderRepository
    audit: AuditLog
    wallet: Wallet
    depot_system: DepotSystem
    catalog: ProductCatalog
    one_time_values: OneTimeValues
    clock: Clock
    new_id: IdFactory

    async def place_order(
        self,
        credentials: AgentCredentials,
        case_id: str,
        isin: str,
        side: OrderSide,
        amount: Decimal,
    ) -> OrderView:
        """Place an order. Executed at once if the mandate covers it, otherwise it waits."""
        mandate = await self.authorizer.authorize(credentials)
        case = await self._load_case(case_id)
        if case.customer_id != mandate.customer_id:
            raise AccessDenied(DenialReason.NOT_YOUR_CASE)
        if case.status is not CaseStatus.OPENED or case.profile is None:
            await self.audit.append(
                case.id,
                "process_violation",
                Actor.AGENT,
                {"status": case.status.value, "attempted": "place_order"},
            )
            raise ProcessViolation("orders are possible only after the depot was opened")
        product = await self.catalog.find(isin)
        if product is None:
            raise NotFound(f"product {isin}")
        if amount <= 0:
            raise ValueError("amount must be positive")

        # The same order still waiting for the customer is checked again instead of being
        # placed twice: the mandate presented now may cover what an earlier one did not.
        waiting = next(
            (
                order
                for order in await self.orders.list_for_case(case.id)
                if order.status is OrderStatus.AWAITING_CUSTOMER
                and (order.isin, order.side, order.amount) == (isin, side, amount)
            ),
            None,
        )
        purchases = (
            order.amount
            for order in await self.orders.list_for_mandate(mandate.id)
            if order.side is OrderSide.BUY
            and order.status in BUDGET_RELEVANT
            and order.id != (waiting.id if waiting else None)
        )
        decision = evaluate(
            ORDER_RULES,
            OrderContext(
                mandate=mandate,
                profile=case.profile,
                product=product,
                side=side,
                amount=amount,
                already_spent=sum(purchases, start=Decimal(0)),
            ),
        )
        now = self.clock()
        if waiting:
            # The open question to the customer is taken back; if one remains, it is asked anew.
            await self.wallet.withdraw_confirmation_request(waiting.id)
            order = waiting.model_copy(
                update={"mandate_id": mandate.id, "findings": decision.findings, "updated_at": now}
            )
        else:
            order = Order(
                id=self.new_id(),
                case_id=case.id,
                mandate_id=mandate.id,
                isin=isin,
                side=side,
                amount=amount,
                status=OrderStatus.PROPOSED,
                findings=decision.findings,
                created_at=now,
                updated_at=now,
            )
        event = EVENT_FOR_OUTCOME.get(decision.outcome, OrderEvent.REJECTED)
        record = {
            "outcome": decision.outcome.value,
            "rules": decision.rule_ids,
            "mandate_id": mandate.id,
            "checked_again": waiting is not None,
        }
        if event is OrderEvent.COVERED:
            order = await self._execute(order, case, event, Actor.AGENT, record)
        else:
            order = await self._advance(order, event, Actor.SYSTEM, record)
        if order.status is OrderStatus.AWAITING_CUSTOMER:
            # The request goes to the wallet directly, so the customer sees what the provider
            # will execute and not what an agent says it will.
            await self.wallet.request_confirmation(
                ConfirmationRequest(
                    customer_id=case.customer_id,
                    subject_id=order.id,
                    content_hash=order.content_hash(),
                    summary=describe(order, product),
                    reasons=tuple(finding.message for finding in order.findings),
                )
            )
        return order_view(order)

    async def get_order(self, credentials: AgentCredentials, order_id: str) -> OrderView:
        mandate = await self.authorizer.authorize(credentials)
        order = await self._load_order(order_id)
        case = await self._load_case(order.case_id)
        if case.customer_id != mandate.customer_id:
            raise AccessDenied(DenialReason.NOT_YOUR_CASE)
        return order_view(order)

    async def confirm_order(self, order_id: str, confirmation_token: str) -> OrderView:
        """Execute a waiting order on the customer's signed confirmation.

        The confirmation proves itself, so it does not matter who delivers it.
        """
        order = await self._load_order(order_id)
        case = await self._load_case(order.case_id)
        try:
            ORDER_PROCESS.next_state(order.status, OrderEvent.CONFIRMED)
        except InvalidTransition as violation:
            raise ProcessViolation(str(violation)) from violation

        try:
            confirmation = verify_confirmation(
                confirmation_token, resolve_key=self.trusted_wallet_keys, now=self.clock()
            )
        except ArtefactError as error:
            raise await self._refused(case, DenialReason.INVALID_CONFIRMATION, order) from error
        matches = (
            confirmation.customer_id == case.customer_id
            and confirmation.subject_id == order.id
            and confirmation.content_hash == order.content_hash()
        )
        if not matches:
            raise await self._refused(case, DenialReason.CONFIRMATION_MISMATCH, order)
        if not await self.one_time_values.use_once(confirmation.id, confirmation.expires_at):
            raise await self._refused(case, DenialReason.ALREADY_USED, order)

        order = await self._execute(
            order, case, OrderEvent.CONFIRMED, Actor.CUSTOMER, {"confirmation_id": confirmation.id}
        )
        return order_view(order)

    async def cancel_order(self, order_id: str) -> OrderView:
        """The customer declined a waiting order."""
        order = await self._load_order(order_id)
        try:
            order = await self._advance(order, OrderEvent.CANCELLED, Actor.CUSTOMER, {})
        except InvalidTransition as violation:
            raise ProcessViolation(str(violation)) from violation
        return order_view(order)

    # --- helpers ---

    async def _load_case(self, case_id: str) -> Case:
        case = await self.cases.get(case_id)
        if case is None:
            raise NotFound(f"case {case_id}")
        return case

    async def _load_order(self, order_id: str) -> Order:
        order = await self.orders.get(order_id)
        if order is None:
            raise NotFound(f"order {order_id}")
        return order

    async def _refused(self, case: Case, reason: DenialReason, order: Order) -> AccessDenied:
        await self.audit.append(
            case.id,
            "confirmation_refused",
            Actor.SYSTEM,
            {"order_id": order.id, "reason": reason.value},
        )
        return AccessDenied(reason)

    async def _advance(
        self, order: Order, event: OrderEvent, actor: Actor, record: dict[str, Any]
    ) -> Order:
        """Move the order to its next state, store it and record why."""
        previous = order.status
        order = order.model_copy(
            update={
                "status": ORDER_PROCESS.next_state(previous, event),
                "updated_at": self.clock(),
            }
        )
        await self.orders.save(order)
        await self.audit.append(
            order.case_id,
            f"order_{event.value}",
            actor,
            {"order_id": order.id, "from": previous.value, "to": order.status.value, **record},
        )
        return order

    async def _execute(
        self, order: Order, case: Case, event: OrderEvent, actor: Actor, record: dict[str, Any]
    ) -> Order:
        assert case.depot_number is not None
        ORDER_PROCESS.next_state(order.status, event)  # refuse before touching the depot system
        await self.depot_system.execute_order(case.depot_number, order)
        order = await self._advance(order, event, actor, record)
        product = await self.catalog.find(order.isin)
        await self.wallet.notify(case.customer_id, f"Ausgeführt: {describe(order, product)}")
        return order
