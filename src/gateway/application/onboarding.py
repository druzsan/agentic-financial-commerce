"""Opening a depot: the use cases an agent and the back office can trigger."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from artefacts.mandate import Mandate
from artefacts.vocabulary import Operation
from gateway.application.authorization import AgentCredentials, Authorizer
from gateway.application.errors import AccessDenied, DenialReason, NotFound, ProcessViolation
from gateway.application.views import CaseView, ReviewItem, case_view, review_item
from gateway.domain.audit import Actor
from gateway.domain.cases import CASE_PROCESS, Case, CaseEvent, CaseStatus
from gateway.domain.policy import Decision, Outcome, combine, evaluate
from gateway.domain.rules import (
    IDENTITY_RULES,
    SCREENING_RULES,
    IdentityContext,
    ScreeningContext,
)
from gateway.domain.state_machine import InvalidTransition
from gateway.ports import (
    AuditLog,
    CaseRepository,
    Clock,
    DepotSystem,
    IdFactory,
    Screening,
    Wallet,
)


@dataclass(frozen=True)
class OnboardingService:
    provider_name: str
    depot_models: frozenset[str]
    authorizer: Authorizer
    cases: CaseRepository
    audit: AuditLog
    wallet: Wallet
    screening: Screening
    depot_system: DepotSystem
    clock: Clock
    new_id: IdFactory

    async def start_case(
        self, credentials: AgentCredentials, depot_model: str, partner_bank_id: str | None = None
    ) -> CaseView:
        """Open a case. Requires a mandate that covers depot opening and data release."""
        mandate = await self.authorizer.authorize(credentials)
        if Operation.OPEN_DEPOT not in mandate.operations or not mandate.data_release:
            raise AccessDenied(
                DenialReason.OPERATION_NOT_IN_MANDATE,
                "mandate must cover depot opening and data release",
            )
        if depot_model not in self.depot_models:
            raise NotFound(f"depot model {depot_model}")
        now = self.clock()
        case = Case(
            id=self.new_id(),
            status=CaseStatus.STARTED,
            mandate_id=mandate.id,
            customer_id=mandate.customer_id,
            depot_model=depot_model,
            partner_bank_id=partner_bank_id,
            created_at=now,
            updated_at=now,
        )
        await self.cases.save(case)
        await self.audit.append(
            case.id,
            "case_started",
            Actor.AGENT,
            {"mandate_id": mandate.id, "depot_model": depot_model},
        )
        return case_view(case)

    async def identify(self, credentials: AgentCredentials, case_id: str) -> CaseView:
        """Obtain the customer's data from the wallet and run all checks on it.

        The agent only triggers this step. The data flows from the wallet to the provider and
        never passes through the agent.
        """
        mandate, case = await self._authorized_case(credentials, case_id)
        await self._require(case, CaseEvent.IDENTITY_ACCEPTED)

        data = await self.wallet.release_customer_data(credentials.mandate_token)
        if data.customer_id != mandate.customer_id:
            raise AccessDenied(DenialReason.INVALID_MANDATE, "data belongs to another customer")

        on_identity = evaluate(
            IDENTITY_RULES,
            IdentityContext(identity=data.identity, profile=data.profile, now=self.clock()),
        )
        if on_identity.outcome is Outcome.REJECT:
            case = await self._advance(case, CaseEvent.IDENTITY_REJECTED, Actor.SYSTEM, on_identity)
            return case_view(case)

        case = case.model_copy(update={"identity": data.identity, "profile": data.profile})
        case = await self._advance(case, CaseEvent.IDENTITY_ACCEPTED, Actor.SYSTEM, on_identity)

        screening = await self.screening.screen(data.identity)
        on_screening = evaluate(
            SCREENING_RULES,
            ScreeningContext(
                profile=data.profile,
                pep_hit=screening.pep_hit,
                sanctions_hit=screening.sanctions_hit,
            ),
        )
        decision = combine([*on_identity.findings, *on_screening.findings])
        event = (
            CaseEvent.REVIEW_REQUIRED
            if decision.outcome is Outcome.MANUAL_REVIEW
            else CaseEvent.CHECKS_PASSED
        )
        case = await self._advance(case, event, Actor.SYSTEM, decision)
        return case_view(case)

    async def open_depot(self, credentials: AgentCredentials, case_id: str) -> CaseView:
        """Conclude the contract and create the depot. Only possible after all checks."""
        _, case = await self._authorized_case(credentials, case_id)
        await self._require(case, CaseEvent.DEPOT_OPENED)

        depot_number = await self.depot_system.open_depot(case)
        case = case.model_copy(update={"depot_number": depot_number})
        case = await self._advance(case, CaseEvent.DEPOT_OPENED, Actor.AGENT)
        await self.wallet.notify(
            case.customer_id, f"Ihr Depot {depot_number} wurde in Ihrem Auftrag eröffnet."
        )
        return case_view(case)

    async def get_case(self, credentials: AgentCredentials, case_id: str) -> CaseView:
        _, case = await self._authorized_case(credentials, case_id)
        return case_view(case)

    # --- back office ---

    async def list_cases(self, status: CaseStatus | None = None) -> Sequence[ReviewItem]:
        return [review_item(case) for case in await self.cases.list(status)]

    async def decide_review(self, case_id: str, *, approved: bool, reviewer: str) -> CaseView:
        """Decision of the back office on a case in manual review."""
        case = await self._load(case_id)
        event = CaseEvent.REVIEW_APPROVED if approved else CaseEvent.REVIEW_REJECTED
        try:
            case = await self._advance(case, event, Actor.BACK_OFFICE, reviewer=reviewer)
        except InvalidTransition as violation:
            raise ProcessViolation(str(violation)) from violation
        note = (
            "Die Prüfung Ihres Antrags ist abgeschlossen. Die Depoteröffnung wird fortgesetzt."
            if approved
            else "Ihr Antrag kann leider nicht angenommen werden."
        )
        await self.wallet.notify(case.customer_id, note)
        return case_view(case)

    # --- helpers ---

    async def _load(self, case_id: str) -> Case:
        case = await self.cases.get(case_id)
        if case is None:
            raise NotFound(f"case {case_id}")
        return case

    async def _authorized_case(
        self, credentials: AgentCredentials, case_id: str
    ) -> tuple[Mandate, Case]:
        mandate = await self.authorizer.authorize(credentials)
        case = await self._load(case_id)
        # A case belongs to the customer, not to the mandate that started it: the customer may
        # replace a mandate by another one, and the agent continues with the new one.
        if case.customer_id != mandate.customer_id:
            raise AccessDenied(DenialReason.NOT_YOUR_CASE)
        return mandate, case

    async def _require(self, case: Case, event: CaseEvent) -> None:
        """Refuse and record a request that the process does not allow at this point."""
        try:
            CASE_PROCESS.next_state(case.status, event)
        except InvalidTransition as violation:
            await self.audit.append(
                case.id,
                "process_violation",
                Actor.AGENT,
                {"status": case.status.value, "attempted": event.value},
            )
            raise ProcessViolation(str(violation)) from violation

    async def _advance(
        self,
        case: Case,
        event: CaseEvent,
        actor: Actor,
        decision: Decision | None = None,
        **details: Any,
    ) -> Case:
        """Move the case to its next state, store it and record why."""
        previous = case.status
        changes: dict[str, Any] = {
            "status": CASE_PROCESS.next_state(previous, event),
            "updated_at": self.clock(),
        }
        record: dict[str, Any] = {"from": previous.value, "to": changes["status"].value, **details}
        if decision is not None:
            changes["findings"] = decision.findings
            record |= {"outcome": decision.outcome.value, "rules": decision.rule_ids}
        case = case.model_copy(update=changes)
        await self.cases.save(case)
        await self.audit.append(case.id, event.value, actor, record)
        return case
