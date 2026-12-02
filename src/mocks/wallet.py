"""Mock of the EUDI Wallet as assumed for 2030.

It holds identity data and the customer-signed profile of each persona, issues mandates and
confirmations with its key, releases data to licensed providers under a mandate, and collects
approval requests and notifications for the customer.

Two groups of endpoints: those a provider calls, and those the customer uses (through the
wallet view of the user interface).
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from artefacts.confirmation import issue_confirmation
from artefacts.keys import derive_demo_key, public_key_to_text
from artefacts.mandate import Mandate, issue_mandate, verify_mandate
from artefacts.tokens import ArtefactError
from artefacts.vocabulary import Operation, ProductClass
from artefacts.wallet_data import CustomerData
from mocks.personas import new_customer, personas
from mocks.register import Register

WALLET_KEY_ID = "wallet-demo-1"
CONFIRMATION_LIFETIME = timedelta(minutes=10)


class MandateRequest(BaseModel):
    """What the customer enters when issuing a mandate."""

    agent_key: str
    operations: frozenset[Operation]
    providers: frozenset[str] | None = None
    product_classes: frozenset[ProductClass]
    max_per_order: Decimal
    max_total: Decimal
    data_release: bool = True
    valid_days: int = 30


class NewCustomer(BaseModel):
    """What someone enters to add a customer of their own to the demo."""

    given_name: str
    family_name: str
    birth_date: date
    us_tax_resident: bool = False
    politically_exposed: bool = False
    experienced_with: frozenset[ProductClass] = frozenset()


class IssuedMandate(BaseModel):
    mandate: Mandate
    token: str
    revoked: bool = False


class Presentation(BaseModel):
    mandate_token: str


class Notification(BaseModel):
    customer_id: str
    provider_id: str = ""
    provider_name: str = ""
    message: str
    at: datetime | None = None


class RequestStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    DECLINED = "declined"
    WITHDRAWN = "withdrawn"
    """Taken back by the provider; the customer no longer has to decide."""


class Withdrawal(BaseModel):
    subject_id: str


class ConfirmationRequest(BaseModel):
    """An approval request as sent by a provider and shown to the customer."""

    id: str = ""
    customer_id: str
    provider_id: str = ""
    provider_name: str = ""
    subject_id: str
    content_hash: str
    summary: str
    reasons: tuple[str, ...] = ()
    confirm_url: str
    decline_url: str
    status: RequestStatus = RequestStatus.PENDING


@dataclass
class Wallet:
    register: Register
    key = derive_demo_key("wallet")
    customers: dict[str, CustomerData] = field(default_factory=lambda: personas(datetime.now(UTC)))
    mandates: dict[str, IssuedMandate] = field(default_factory=dict)
    notifications: list[Notification] = field(default_factory=list)
    requests: dict[str, ConfirmationRequest] = field(default_factory=dict)

    def trusted_key(self, key_id: str) -> Ed25519PublicKey | None:
        return self.key.public_key() if key_id == WALLET_KEY_ID else None

    def customer(self, customer_id: str) -> CustomerData:
        if customer_id not in self.customers:
            raise HTTPException(404, "unknown customer")
        return self.customers[customer_id]

    def issue(self, customer_id: str, request: MandateRequest) -> IssuedMandate:
        now = datetime.now(UTC)
        mandate = Mandate(
            **request.model_dump(exclude={"valid_days"}),
            id=uuid.uuid4().hex,
            customer_id=self.customer(customer_id).customer_id,
            issued_at=now,
            valid_until=now + timedelta(days=request.valid_days),
        )
        issued = IssuedMandate(
            mandate=mandate, token=issue_mandate(mandate, self.key, key_id=WALLET_KEY_ID)
        )
        self.mandates[mandate.id] = issued
        return issued

    def release(self, provider_id: str, mandate_token: str) -> CustomerData:
        """Release data only for a valid mandate that covers this provider and data release."""
        try:
            mandate = verify_mandate(
                mandate_token, resolve_key=self.trusted_key, now=datetime.now(UTC)
            )
        except ArtefactError as error:
            raise HTTPException(403, f"mandate refused: {error.code.value}") from error
        issued = self.mandates.get(mandate.id)
        if issued is None or issued.revoked:
            raise HTTPException(403, "mandate revoked or unknown")
        if not mandate.data_release:
            raise HTTPException(403, "mandate does not cover data release")
        if mandate.providers is not None and provider_id not in mandate.providers:
            raise HTTPException(403, "provider is not in the scope of the mandate")
        return self.customer(mandate.customer_id)

    def pending(self, request_id: str) -> ConfirmationRequest:
        request = self.requests.get(request_id)
        if request is None:
            raise HTTPException(404, "unknown request")
        if request.status is not RequestStatus.PENDING:
            raise HTTPException(409, f"request is already {request.status.value}")
        return request

    def sign_confirmation(self, request: ConfirmationRequest) -> str:
        now = datetime.now(UTC)
        return issue_confirmation(
            confirmation_id=uuid.uuid4().hex,
            customer_id=request.customer_id,
            subject_id=request.subject_id,
            content_hash=request.content_hash,
            wallet_key=self.key,
            key_id=WALLET_KEY_ID,
            now=now,
            expires_at=now + CONFIRMATION_LIFETIME,
        )


def wallet_router(wallet: Wallet) -> APIRouter:
    router = APIRouter(prefix="/wallet", tags=["wallet"])

    def licensed_provider(x_provider_id: Annotated[str, Header()]) -> str:
        """Only providers with an active licence in the register may talk to the wallet."""
        if not wallet.register.is_active(x_provider_id):
            raise HTTPException(403, "provider is not licensed")
        return x_provider_id

    provider = Annotated[str, Depends(licensed_provider)]

    # --- called by providers ---

    @router.get("/keys")
    async def keys() -> dict[str, str]:
        return {WALLET_KEY_ID: public_key_to_text(wallet.key.public_key())}

    @router.post("/presentations")
    async def present(body: Presentation, provider_id: provider) -> CustomerData:
        data = wallet.release(provider_id, body.mandate_token)
        wallet.notifications.append(
            Notification(
                customer_id=data.customer_id,
                provider_id=provider_id,
                provider_name=wallet.register.name_of(provider_id),
                message="Identitätsdaten und Kundenprofil wurden gemäß Mandat freigegeben.",
                at=datetime.now(UTC),
            )
        )
        return data

    @router.get("/mandates/{mandate_id}/status")
    async def mandate_status(mandate_id: str) -> dict[str, bool]:
        issued = wallet.mandates.get(mandate_id)
        return {"revoked": issued is None or issued.revoked}

    @router.post("/notifications", status_code=201)
    async def notify(body: Notification, provider_id: provider) -> None:
        wallet.notifications.append(
            body.model_copy(
                update={
                    "provider_id": provider_id,
                    "provider_name": wallet.register.name_of(provider_id),
                    "at": datetime.now(UTC),
                }
            )
        )

    @router.post("/confirmation-requests", status_code=201)
    async def request_confirmation(body: ConfirmationRequest, provider_id: provider) -> None:
        request = body.model_copy(
            update={
                "id": uuid.uuid4().hex,
                "provider_id": provider_id,
                "provider_name": wallet.register.name_of(provider_id),
                "status": RequestStatus.PENDING,
            }
        )
        wallet.requests[request.id] = request

    @router.post("/confirmation-requests/withdrawal")
    async def withdraw_request(body: Withdrawal, provider_id: provider) -> None:
        """A provider takes back its own open requests about one subject."""
        for request in wallet.requests.values():
            if (
                request.provider_id == provider_id
                and request.subject_id == body.subject_id
                and request.status is RequestStatus.PENDING
            ):
                wallet.requests[request.id] = request.model_copy(
                    update={"status": RequestStatus.WITHDRAWN}
                )

    # --- used by the customer ---

    @router.get("/customers")
    async def list_customers() -> list[dict[str, str]]:
        return [
            {"id": c.customer_id, "name": f"{c.identity.given_name} {c.identity.family_name}"}
            for c in wallet.customers.values()
        ]

    @router.post("/customers", status_code=201)
    async def add_customer(body: NewCustomer) -> dict[str, str]:
        """Add a customer with identity data and a freshly signed profile."""
        data = new_customer(uuid.uuid4().hex[:8], **body.model_dump(), now=datetime.now(UTC))
        wallet.customers[data.customer_id] = data
        name = f"{data.identity.given_name} {data.identity.family_name}"
        return {"id": data.customer_id, "name": name}

    @router.get("/customers/{customer_id}")
    async def holdings(customer_id: str) -> CustomerData:
        """What the wallet holds for this customer: identity data and the signed profile."""
        return wallet.customer(customer_id)

    @router.post("/customers/{customer_id}/mandates", status_code=201)
    async def issue(customer_id: str, body: MandateRequest) -> IssuedMandate:
        return wallet.issue(customer_id, body)

    @router.get("/customers/{customer_id}/mandates")
    async def list_mandates(customer_id: str) -> list[IssuedMandate]:
        return [m for m in wallet.mandates.values() if m.mandate.customer_id == customer_id]

    @router.post("/mandates/{mandate_id}/revocation")
    async def revoke(mandate_id: str) -> IssuedMandate:
        if mandate_id not in wallet.mandates:
            raise HTTPException(404, "unknown mandate")
        wallet.mandates[mandate_id] = wallet.mandates[mandate_id].model_copy(
            update={"revoked": True}
        )
        return wallet.mandates[mandate_id]

    @router.get("/customers/{customer_id}/notifications")
    async def list_notifications(customer_id: str) -> list[Notification]:
        return [n for n in wallet.notifications if n.customer_id == customer_id]

    @router.get("/customers/{customer_id}/confirmation-requests")
    async def list_requests(customer_id: str) -> list[ConfirmationRequest]:
        return [r for r in wallet.requests.values() if r.customer_id == customer_id]

    @router.post("/confirmation-requests/{request_id}/approval")
    async def approve(request_id: str) -> Any:
        """The customer approves: the wallet signs and delivers the confirmation itself."""
        request = wallet.pending(request_id)
        token = wallet.sign_confirmation(request)
        async with httpx2.AsyncClient() as http:
            response = await http.post(request.confirm_url, json={"confirmation_token": token})
        if response.is_error:
            raise HTTPException(502, f"provider refused the confirmation: {response.text}")
        wallet.requests[request_id] = request.model_copy(update={"status": RequestStatus.APPROVED})
        return response.json()

    @router.post("/confirmation-requests/{request_id}/refusal")
    async def decline(request_id: str) -> Any:
        request = wallet.pending(request_id)
        async with httpx2.AsyncClient() as http:
            response = await http.post(request.decline_url)
        if response.is_error:
            raise HTTPException(502, f"provider did not accept the refusal: {response.text}")
        wallet.requests[request_id] = request.model_copy(update={"status": RequestStatus.DECLINED})
        return response.json()

    return router
