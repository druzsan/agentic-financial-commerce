"""End-to-end scenarios against the core, without network or database."""

from datetime import timedelta
from decimal import Decimal

import pytest

from artefacts.keys import generate_private_key
from artefacts.mandate import issue_mandate
from artefacts.vocabulary import Operation
from gateway.application.authorization import SECURITY_SUBJECT
from gateway.application.errors import AccessDenied, DenialReason, ProcessViolation
from gateway.application.views import REVIEW_NOTE
from gateway.domain.audit import chain_is_intact
from gateway.domain.cases import AgentAction, CaseStatus
from gateway.domain.orders import OrderSide, OrderStatus
from tests.gateway.support import INDEX_FUND, MANAGED_FUND, WALLET_KEY_ID, World


@pytest.fixture
def world() -> World:
    return World()


# --- opening a depot ----------------------------------------------------------------------


async def test_happy_path_needs_no_customer_interaction(world: World) -> None:
    mandate = world.mandate("anna")

    case = await world.onboarding.start_case(world.credentials(mandate), "standard")
    assert case.status is CaseStatus.STARTED
    assert case.next_actions == (AgentAction.IDENTIFY,)

    case = await world.onboarding.identify(world.credentials(mandate), case.case_id)
    assert case.status is CaseStatus.CLEARED

    case = await world.onboarding.open_depot(world.credentials(mandate), case.case_id)
    assert case.status is CaseStatus.OPENED
    assert case.depot_number == "DEPOT-0001"
    assert case.next_actions == (AgentAction.PLACE_ORDER,)

    assert world.wallet.notifications == [
        ("anna", "Ihr Depot DEPOT-0001 wurde in Ihrem Auftrag eröffnet.")
    ]
    assert await world.audit_types(case.case_id) == [
        "case_started",
        "identity_accepted",
        "checks_passed",
        "depot_opened",
    ]
    assert chain_is_intact(await world.audit.events(case.case_id))


async def test_pep_hit_waits_for_the_back_office(world: World) -> None:
    mandate = world.mandate("bernd")
    case = await world.onboarding.start_case(world.credentials(mandate), "standard")

    case = await world.onboarding.identify(world.credentials(mandate), case.case_id)
    assert case.status is CaseStatus.IN_REVIEW
    assert case.notes == (REVIEW_NOTE,)  # the agent does not learn the reason
    assert case.next_actions == (AgentAction.WAIT,)

    with pytest.raises(ProcessViolation):
        await world.onboarding.open_depot(world.credentials(mandate), case.case_id)

    (waiting,) = await world.onboarding.list_cases(CaseStatus.IN_REVIEW)
    assert waiting.customer_name == "Bernd Brandt"  # the back office sees who and why
    assert [finding.rule_id for finding in waiting.findings] == ["pep"]

    case = await world.onboarding.decide_review(case.case_id, approved=True, reviewer="m.keller")
    assert case.status is CaseStatus.CLEARED
    case = await world.onboarding.open_depot(world.credentials(mandate), case.case_id)
    assert case.status is CaseStatus.OPENED

    review = (await world.audit.events(case.case_id))[2]
    assert review.type == "review_required"
    assert review.data["rules"] == ["pep"]


async def test_us_tax_residency_is_rejected_with_a_reason(world: World) -> None:
    mandate = world.mandate("dana")
    case = await world.onboarding.start_case(world.credentials(mandate), "standard")
    case = await world.onboarding.identify(world.credentials(mandate), case.case_id)
    assert case.status is CaseStatus.REJECTED
    assert case.notes == (
        "Für Personen mit US-Steuerpflicht ist die Depoteröffnung nicht möglich.",
    )
    assert case.next_actions == ()


# --- manipulation -------------------------------------------------------------------------


async def test_skipping_identification_is_refused_and_recorded(world: World) -> None:
    mandate = world.mandate("anna")
    case = await world.onboarding.start_case(world.credentials(mandate), "standard")

    with pytest.raises(ProcessViolation):
        await world.onboarding.open_depot(world.credentials(mandate), case.case_id)

    assert world.depot_system.depots == []
    assert (await world.audit_types(case.case_id))[-1] == "process_violation"


async def test_altered_mandate_is_refused(world: World) -> None:
    mandate = world.mandate("anna")
    richer = mandate.model_copy(update={"max_total": Decimal("1000000")})
    forged = issue_mandate(richer, generate_private_key(), key_id=WALLET_KEY_ID)

    with pytest.raises(AccessDenied) as denied:
        await world.onboarding.start_case(world.credentials(richer, forged), "standard")
    assert denied.value.reason is DenialReason.INVALID_MANDATE
    assert await world.audit_types(SECURITY_SUBJECT) == ["access_denied"]


async def test_a_proof_cannot_be_replayed(world: World) -> None:
    mandate = world.mandate("anna")
    credentials = world.credentials(mandate)
    await world.onboarding.start_case(credentials, "standard")

    with pytest.raises(AccessDenied) as denied:
        await world.onboarding.start_case(credentials, "standard")
    assert denied.value.reason is DenialReason.ALREADY_USED


async def test_a_copied_mandate_is_useless_without_the_agent_key(world: World) -> None:
    mandate = world.mandate("anna")
    thief = World()  # has its own agent key
    stolen = thief.credentials(mandate, world.sign(mandate))

    with pytest.raises(AccessDenied) as denied:
        await world.onboarding.start_case(stolen, "standard")
    assert denied.value.reason is DenialReason.INVALID_PROOF


async def test_revocation_takes_effect_at_the_next_request(world: World) -> None:
    mandate = world.mandate("anna")
    case = await world.onboarding.start_case(world.credentials(mandate), "standard")
    world.wallet.revoked.add(mandate.id)

    with pytest.raises(AccessDenied) as denied:
        await world.onboarding.identify(world.credentials(mandate), case.case_id)
    assert denied.value.reason is DenialReason.MANDATE_REVOKED


async def test_an_expired_mandate_is_refused(world: World) -> None:
    mandate = world.mandate("anna")
    world.now += timedelta(days=31)
    with pytest.raises(AccessDenied) as denied:
        await world.onboarding.start_case(world.credentials(mandate), "standard")
    assert denied.value.reason is DenialReason.INVALID_MANDATE


async def test_a_mandate_without_depot_opening_cannot_start_a_case(world: World) -> None:
    mandate = world.mandate("anna", operations=frozenset({Operation.BUY}))
    with pytest.raises(AccessDenied) as denied:
        await world.onboarding.start_case(world.credentials(mandate), "standard")
    assert denied.value.reason is DenialReason.OPERATION_NOT_IN_MANDATE


async def test_another_customers_mandate_cannot_touch_the_case(world: World) -> None:
    annas = world.mandate("anna")
    case_id = await world.open_depot_for(annas)
    order = await world.orders.place_order(
        world.credentials(annas), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("200")
    )

    bernds = world.credentials(world.mandate("bernd"))
    for attempt in (
        world.onboarding.get_case(world.credentials(world.mandate("bernd")), case_id),
        world.orders.place_order(bernds, case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("1")),
        world.orders.get_order(world.credentials(world.mandate("bernd")), order.order_id),
    ):
        with pytest.raises(AccessDenied) as denied:
            await attempt
        assert denied.value.reason is DenialReason.NOT_YOUR_CASE


async def test_the_customer_can_continue_with_a_new_mandate(world: World) -> None:
    first = world.mandate("anna")
    case_id = await world.open_depot_for(first)
    world.wallet.revoked.add(first.id)

    second = world.mandate("anna")
    case = await world.onboarding.get_case(world.credentials(second), case_id)
    assert case.status is CaseStatus.OPENED
    order = await world.orders.place_order(
        world.credentials(second), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("200")
    )
    assert order.status is OrderStatus.EXECUTED


# --- orders -------------------------------------------------------------------------------


async def test_order_inside_the_mandate_is_executed_at_once(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)

    order = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("200")
    )
    assert order.status is OrderStatus.EXECUTED
    assert world.depot_system.executed_orders == [order.order_id]
    assert world.wallet.requests == []
    assert world.wallet.notifications[-1] == (
        "anna",
        "Ausgeführt: Kauf über 200,00 €: Indexa MSCI World UCITS ETF (XX0000000001)",
    )


async def test_order_above_the_budget_needs_the_customer(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)

    order = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("900")
    )
    assert order.status is OrderStatus.AWAITING_CUSTOMER
    assert order.reasons == (
        "Der Betrag liegt über dem im Mandat erlaubten Höchstbetrag je Auftrag.",
    )
    assert world.depot_system.executed_orders == []

    # The provider asks the customer directly, through the wallet.
    (request,) = world.wallet.requests
    assert request.summary == "Kauf über 900,00 €: Indexa MSCI World UCITS ETF (XX0000000001)"
    assert request.content_hash == order.content_hash

    order = await world.orders.confirm_order(order.order_id, world.confirm(order))
    assert order.status is OrderStatus.EXECUTED
    assert (await world.audit_types(case_id))[-2:] == [
        "order_step_up_required",
        "order_confirmed",
    ]


async def test_a_waiting_order_is_executed_once_a_new_mandate_covers_it(world: World) -> None:
    opening_only = world.mandate(
        "anna", operations=frozenset({Operation.OPEN_DEPOT}), product_classes=frozenset()
    )
    case_id = await world.open_depot_for(opening_only)
    waiting = await world.orders.place_order(
        world.credentials(opening_only), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("200")
    )
    assert waiting.status is OrderStatus.AWAITING_CUSTOMER
    assert len(world.wallet.requests) == 1

    # The customer issues a mandate that covers buying, and the agent tries again.
    covering = world.mandate("anna")
    repeated = await world.orders.place_order(
        world.credentials(covering), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("200")
    )
    assert repeated.order_id == waiting.order_id  # the same order, not a second one
    assert repeated.status is OrderStatus.EXECUTED
    assert world.wallet.requests == []  # nothing is left for the customer to decide
    assert len(world.depot_system.executed_orders) == 1
    assert (await world.audit_types(case_id))[-2:] == ["order_step_up_required", "order_covered"]


async def test_repeating_an_uncovered_order_asks_the_customer_once(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)
    first = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("900")
    )
    again = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("900")
    )
    assert again.order_id == first.order_id
    assert again.status is OrderStatus.AWAITING_CUSTOMER
    assert again.reasons == first.reasons  # the waiting order does not count against itself
    (request,) = world.wallet.requests
    assert request.content_hash == again.content_hash

    confirmed = await world.orders.confirm_order(again.order_id, world.confirm(again))
    assert confirmed.status is OrderStatus.EXECUTED


async def test_the_total_budget_is_counted_across_orders(world: World) -> None:
    mandate = world.mandate("anna")  # 500 per order, 1000 in total
    case_id = await world.open_depot_for(mandate)

    async def buy(amount: str) -> OrderStatus:
        view = await world.orders.place_order(
            world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal(amount)
        )
        return view.status

    assert await buy("500") is OrderStatus.EXECUTED
    assert await buy("500") is OrderStatus.EXECUTED
    assert await buy("1") is OrderStatus.AWAITING_CUSTOMER


async def test_a_sale_outside_the_mandate_needs_the_customer(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)
    order = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.SELL, Decimal("100")
    )
    assert order.status is OrderStatus.AWAITING_CUSTOMER
    assert order.reasons == ("Diese Art von Auftrag ist im Mandat nicht enthalten.",)


async def test_inexperienced_customer_must_acknowledge_the_warning(world: World) -> None:
    mandate = world.mandate("clara")
    case_id = await world.open_depot_for(mandate)

    order = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("100")
    )
    assert order.status is OrderStatus.AWAITING_CUSTOMER
    assert "nicht angemessen" in order.reasons[0]

    declined = await world.orders.cancel_order(order.order_id)
    assert declined.status is OrderStatus.CANCELLED
    assert world.depot_system.executed_orders == []


async def test_confirmation_for_other_content_is_refused(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)
    small = await world.orders.place_order(
        world.credentials(mandate), case_id, MANAGED_FUND.isin, OrderSide.BUY, Decimal("100")
    )
    large = await world.orders.place_order(
        world.credentials(mandate), case_id, MANAGED_FUND.isin, OrderSide.BUY, Decimal("400")
    )
    approval_of_the_small_order = world.confirm(small)

    with pytest.raises(AccessDenied) as denied:
        await world.orders.confirm_order(large.order_id, approval_of_the_small_order)
    assert denied.value.reason is DenialReason.CONFIRMATION_MISMATCH
    assert (await world.audit_types(case_id))[-1] == "confirmation_refused"


async def test_confirmation_by_someone_else_is_refused(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)
    order = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.SELL, Decimal("100")
    )
    with pytest.raises(AccessDenied) as denied:
        await world.orders.confirm_order(order.order_id, world.confirm(order, "bernd"))
    assert denied.value.reason is DenialReason.CONFIRMATION_MISMATCH


async def test_an_order_cannot_be_confirmed_twice(world: World) -> None:
    mandate = world.mandate("anna")
    case_id = await world.open_depot_for(mandate)
    order = await world.orders.place_order(
        world.credentials(mandate), case_id, INDEX_FUND.isin, OrderSide.SELL, Decimal("100")
    )
    confirmation = world.confirm(order)
    await world.orders.confirm_order(order.order_id, confirmation)

    with pytest.raises(ProcessViolation):
        await world.orders.confirm_order(order.order_id, confirmation)
    assert len(world.depot_system.executed_orders) == 1


async def test_no_order_before_the_depot_is_open(world: World) -> None:
    mandate = world.mandate("anna")
    case = await world.onboarding.start_case(world.credentials(mandate), "standard")
    with pytest.raises(ProcessViolation):
        await world.orders.place_order(
            world.credentials(mandate), case.case_id, INDEX_FUND.isin, OrderSide.BUY, Decimal("1")
        )
