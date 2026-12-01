"""REST endpoints for everyone who is not an agent: wallet, back office, auditors.

Authentication of back-office users is out of scope of the prototype.
"""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from gateway.application.errors import AccessDenied, NotFound, ProcessViolation
from gateway.application.onboarding import OnboardingService
from gateway.application.orders import OrderService
from gateway.application.views import CaseView, OrderView, ReviewItem
from gateway.domain.audit import AuditEvent, chain_is_intact
from gateway.domain.cases import CaseStatus
from gateway.ports import AuditLog


class SignedConfirmation(BaseModel):
    confirmation_token: str


class ReviewDecision(BaseModel):
    approved: bool
    reviewer: str


class AuditTrail(BaseModel):
    events: Sequence[AuditEvent]
    chain_intact: bool
    """Whether the hash chain of the events is unbroken."""


def wallet_router(orders: OrderService) -> APIRouter:
    """Where the customer's wallet delivers decisions on approval requests."""
    router = APIRouter(prefix="/orders", tags=["wallet callbacks"])

    @router.post("/{order_id}/confirmation")
    async def confirm(order_id: str, body: SignedConfirmation) -> OrderView:
        return await orders.confirm_order(order_id, body.confirmation_token)

    @router.post("/{order_id}/cancellation")
    async def cancel(order_id: str) -> OrderView:
        return await orders.cancel_order(order_id)

    return router


def back_office_router(onboarding: OnboardingService, audit: AuditLog) -> APIRouter:
    router = APIRouter(tags=["back office"])

    @router.get("/backoffice/cases")
    async def list_cases(status: CaseStatus | None = None) -> Sequence[ReviewItem]:
        return await onboarding.list_cases(status)

    @router.post("/backoffice/cases/{case_id}/decision")
    async def decide(case_id: str, body: ReviewDecision) -> CaseView:
        return await onboarding.decide_review(
            case_id, approved=body.approved, reviewer=body.reviewer
        )

    @router.get("/audit/{subject_id}")
    async def audit_trail(subject_id: str) -> AuditTrail:
        events = await audit.events(subject_id)
        return AuditTrail(events=events, chain_intact=chain_is_intact(events))

    return router


def install_error_handlers(app: FastAPI) -> None:
    statuses: dict[type[Exception], int] = {
        AccessDenied: 403,
        NotFound: 404,
        ProcessViolation: 409,
    }
    for error_type, status in statuses.items():

        def respond(_: Request, error: Exception, status: int = status) -> JSONResponse:
            return JSONResponse({"detail": str(error)}, status_code=status)

        app.add_exception_handler(error_type, respond)
