"""The policy engine: deterministic rules decide what happens next.

A rule is a condition with a fixed consequence and a stated basis. The engine evaluates all
rules of a step and returns the strictest outcome together with every rule that applied, so a
decision can be explained and audited. No language model is involved.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class Outcome(StrEnum):
    ALLOW = "allow"
    CUSTOMER_STEP_UP = "customer_step_up"
    """A personal act of the customer is required."""
    ADVISOR_HANDOFF = "advisor_handoff"
    MANUAL_REVIEW = "manual_review"
    """The back office of the provider has to decide."""
    REJECT = "reject"


STRICTNESS: tuple[Outcome, ...] = (
    Outcome.ALLOW,
    Outcome.CUSTOMER_STEP_UP,
    Outcome.ADVISOR_HANDOFF,
    Outcome.MANUAL_REVIEW,
    Outcome.REJECT,
)
"""From least to most strict. The strictest applicable outcome wins."""


class Basis(StrEnum):
    """Why a rule exists. Lets a reader tell legal duties from business choices."""

    LAW = "law"
    BUSINESS = "business"
    MANDATE = "mandate"


@dataclass(frozen=True)
class Rule[C]:
    id: str
    outcome: Outcome
    basis: Basis
    reference: str
    """The legal provision or policy the rule implements."""
    message: str
    """Explanation for a person, in German."""
    applies: Callable[[C], bool]


class Finding(BaseModel):
    """A rule that applied to a concrete case."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    outcome: Outcome
    basis: Basis
    reference: str
    message: str


class Decision(BaseModel):
    model_config = ConfigDict(frozen=True)

    outcome: Outcome
    findings: tuple[Finding, ...]

    @property
    def rule_ids(self) -> list[str]:
        return [finding.rule_id for finding in self.findings]


def evaluate[C](rules: Sequence[Rule[C]], context: C) -> Decision:
    findings = tuple(
        Finding(
            rule_id=rule.id,
            outcome=rule.outcome,
            basis=rule.basis,
            reference=rule.reference,
            message=rule.message,
        )
        for rule in rules
        if rule.applies(context)
    )
    return combine(findings)


def combine(findings: Sequence[Finding]) -> Decision:
    outcome = max((finding.outcome for finding in findings), key=STRICTNESS.index, default=None)
    return Decision(outcome=outcome or Outcome.ALLOW, findings=tuple(findings))
