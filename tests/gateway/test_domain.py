from datetime import UTC, datetime
from decimal import Decimal

import pytest

from gateway.domain.audit import Actor, AuditEvent, chain_is_intact, next_event
from gateway.domain.cases import CASE_PROCESS, NEXT_ACTIONS, CaseEvent, CaseStatus
from gateway.domain.orders import ORDER_PROCESS, OrderEvent, OrderSide, OrderStatus
from gateway.domain.policy import Basis, Finding, Outcome, combine, evaluate
from gateway.domain.rules import (
    IDENTITY_RULES,
    ORDER_RULES,
    SCREENING_RULES,
    IdentityContext,
    OrderContext,
    ScreeningContext,
)
from gateway.domain.state_machine import InvalidTransition
from tests.gateway.support import INDEX_FUND, MANAGED_FUND, PERSONAS, START, World

# --- state machine ------------------------------------------------------------------------


def test_case_follows_the_process() -> None:
    status = CaseStatus.STARTED
    for event in (CaseEvent.IDENTITY_ACCEPTED, CaseEvent.CHECKS_PASSED, CaseEvent.DEPOT_OPENED):
        status = CASE_PROCESS.next_state(status, event)
    assert status is CaseStatus.OPENED


def test_a_step_cannot_be_skipped() -> None:
    with pytest.raises(InvalidTransition):
        CASE_PROCESS.next_state(CaseStatus.STARTED, CaseEvent.DEPOT_OPENED)


def test_a_case_in_review_can_only_be_decided_by_review() -> None:
    assert CASE_PROCESS.allowed_events(CaseStatus.IN_REVIEW) == {
        CaseEvent.REVIEW_APPROVED,
        CaseEvent.REVIEW_REJECTED,
    }


def test_final_states_allow_nothing() -> None:
    assert not CASE_PROCESS.allowed_events(CaseStatus.REJECTED)
    assert not ORDER_PROCESS.allowed_events(OrderStatus.EXECUTED)
    assert not ORDER_PROCESS.allowed_events(OrderStatus.CANCELLED)


def test_every_case_status_tells_the_agent_what_comes_next() -> None:
    assert set(NEXT_ACTIONS) == set(CaseStatus)


def test_an_executed_order_cannot_be_confirmed_again() -> None:
    with pytest.raises(InvalidTransition):
        ORDER_PROCESS.next_state(OrderStatus.EXECUTED, OrderEvent.CONFIRMED)


# --- policy -------------------------------------------------------------------------------


def a_finding(outcome: Outcome) -> Finding:
    return Finding(
        rule_id=outcome.value, outcome=outcome, basis=Basis.LAW, reference="-", message="-"
    )


def test_no_finding_means_allow() -> None:
    assert combine([]).outcome is Outcome.ALLOW


def test_the_strictest_outcome_wins() -> None:
    decision = combine([a_finding(Outcome.CUSTOMER_STEP_UP), a_finding(Outcome.MANUAL_REVIEW)])
    assert decision.outcome is Outcome.MANUAL_REVIEW
    assert len(decision.findings) == 2


@pytest.mark.parametrize(
    ("customer_id", "outcome", "rules"),
    [
        ("anna", Outcome.ALLOW, []),
        ("dana", Outcome.REJECT, ["us_person", "foreign_tax_residency"]),
        ("emil", Outcome.REJECT, ["minor"]),
    ],
)
def test_identity_rules(customer_id: str, outcome: Outcome, rules: list[str]) -> None:
    data = PERSONAS[customer_id]
    decision = evaluate(
        IDENTITY_RULES, IdentityContext(identity=data.identity, profile=data.profile, now=START)
    )
    assert decision.outcome is outcome
    assert decision.rule_ids == rules


def test_a_pep_hit_goes_to_manual_review() -> None:
    context = ScreeningContext(profile=PERSONAS["bernd"].profile, pep_hit=True, sanctions_hit=False)
    assert evaluate(SCREENING_RULES, context).outcome is Outcome.MANUAL_REVIEW


def order_context(**changes: object) -> OrderContext:
    fields: dict[str, object] = {
        "mandate": World().mandate(),
        "profile": PERSONAS["anna"].profile,
        "product": INDEX_FUND,
        "side": OrderSide.BUY,
        "amount": Decimal("100"),
        "already_spent": Decimal("0"),
    }
    return OrderContext(**(fields | changes))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("changes", "rules"),
    [
        ({}, []),
        ({"amount": Decimal("501")}, ["above_order_limit"]),
        ({"already_spent": Decimal("950")}, ["above_total_budget"]),
        ({"side": OrderSide.SELL}, ["operation_not_in_mandate"]),
        ({"product": MANAGED_FUND}, ["product_class_not_in_mandate"]),
        ({"profile": PERSONAS["clara"].profile}, ["not_appropriate"]),
    ],
)
def test_order_rules(changes: dict[str, object], rules: list[str]) -> None:
    decision = evaluate(ORDER_RULES, order_context(**changes))
    assert decision.rule_ids == rules
    assert decision.outcome is (Outcome.CUSTOMER_STEP_UP if rules else Outcome.ALLOW)


def test_a_sale_does_not_count_against_the_budget() -> None:
    decision = evaluate(ORDER_RULES, order_context(side=OrderSide.SELL, amount=Decimal("99999")))
    assert decision.rule_ids == ["operation_not_in_mandate"]


# --- audit trail --------------------------------------------------------------------------


def a_chain() -> list[AuditEvent]:
    at = datetime(2030, 3, 1, tzinfo=UTC)
    events: list[AuditEvent] = []
    for kind in ("case_started", "identity_accepted", "checks_passed"):
        events.append(
            next_event(
                events[-1] if events else None,
                subject_id="case-1",
                type=kind,
                actor=Actor.SYSTEM,
                data={"n": len(events)},
                at=at,
            )
        )
    return events


def test_an_untouched_chain_is_intact() -> None:
    assert chain_is_intact(a_chain())


def test_changing_an_event_breaks_the_chain() -> None:
    events = a_chain()
    events[1] = events[1].model_copy(update={"data": {"n": 99}})
    assert not chain_is_intact(events)


def test_removing_an_event_breaks_the_chain() -> None:
    events = a_chain()
    del events[1]
    assert not chain_is_intact(events)
