"""Interfaces to everything outside the core.

The application layer depends only on these protocols. The prototype implements them with
PostgreSQL and mocks; a production system implements them with the existing depot system, a
screening provider and a real wallet verifier, without changes to the core.
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict

from artefacts.wallet_data import CustomerData, Identity
from gateway.domain.audit import Actor, AuditEvent
from gateway.domain.cases import Case, CaseStatus
from gateway.domain.orders import Order
from gateway.domain.products import Product
from gateway.domain.simulation import PricePoint

type Clock = Callable[[], datetime]
type IdFactory = Callable[[], str]


class ScreeningResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    pep_hit: bool
    sanctions_hit: bool


class ConfirmationRequest(BaseModel):
    """What the customer is asked to confirm, shown by the wallet, not by the agent."""

    model_config = ConfigDict(frozen=True)

    customer_id: str
    subject_id: str
    content_hash: str
    summary: str
    reasons: tuple[str, ...]


class CaseRepository(Protocol):
    async def get(self, case_id: str) -> Case | None: ...
    async def save(self, case: Case) -> None: ...
    async def list(self, status: CaseStatus | None = None) -> Sequence[Case]: ...


class OrderRepository(Protocol):
    async def get(self, order_id: str) -> Order | None: ...
    async def save(self, order: Order) -> None: ...
    async def list_for_mandate(self, mandate_id: str) -> Sequence[Order]: ...
    async def list_for_case(self, case_id: str) -> Sequence[Order]: ...


class AuditLog(Protocol):
    async def append(
        self, subject_id: str, type: str, actor: Actor, data: Mapping[str, Any]
    ) -> AuditEvent: ...
    async def events(self, subject_id: str) -> Sequence[AuditEvent]: ...


class OneTimeValues(Protocol):
    """Remembers identifiers of proofs and confirmations so that none is accepted twice."""

    async def use_once(self, value: str, expires_at: datetime) -> bool:
        """Return False if the value was used before."""
        ...


class Wallet(Protocol):
    """The customer's wallet, as far as the provider talks to it."""

    async def release_customer_data(self, mandate_token: str) -> CustomerData:
        """Identity data and profile, released because the mandate covers it."""
        ...

    async def is_revoked(self, mandate_id: str) -> bool: ...
    async def notify(self, customer_id: str, message: str) -> None: ...
    async def request_confirmation(self, request: ConfirmationRequest) -> None: ...
    async def withdraw_confirmation_request(self, subject_id: str) -> None:
        """Take back an open request, because the question to the customer has changed."""
        ...


class Screening(Protocol):
    async def screen(self, identity: Identity) -> ScreeningResult: ...


class DepotSystem(Protocol):
    """The existing system that keeps depots and executes orders."""

    async def open_depot(self, case: Case) -> str:
        """Create the depot and return its number."""
        ...

    async def execute_order(self, depot_number: str, order: Order) -> None: ...


class ProductCatalog(Protocol):
    async def find(self, isin: str) -> Product | None: ...


class PriceHistory(Protocol):
    async def monthly(self, isin: str) -> Sequence[PricePoint]:
        """Month-end prices of a product, oldest first."""
        ...
