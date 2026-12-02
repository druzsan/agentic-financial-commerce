"""A small world for scenario tests: one provider, a wallet with personas, and an agent."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from itertools import count
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from artefacts.confirmation import issue_confirmation
from artefacts.keys import generate_private_key, public_key_to_text
from artefacts.mandate import Mandate, issue_mandate
from artefacts.proof import issue_agent_proof
from artefacts.vocabulary import Operation, ProductClass
from artefacts.wallet_data import CustomerData, Identity
from gateway.adapters.memory import (
    InMemoryAuditLog,
    InMemoryCases,
    InMemoryOneTimeValues,
    InMemoryOrders,
)
from gateway.application.authorization import AgentCredentials, Authorizer
from gateway.application.onboarding import OnboardingService
from gateway.application.orders import OrderService
from gateway.application.views import OrderView
from gateway.domain.cases import Case
from gateway.domain.orders import Order
from gateway.domain.products import Product
from gateway.ports import ConfirmationRequest, ScreeningResult
from mocks.personas import PEP_FAMILY_NAMES, personas

START = datetime(2030, 3, 1, 10, 0, tzinfo=UTC)
PROVIDER_ID = "LEI-BLAU-INVEST"
WALLET_KEY_ID = "wallet-1"

INDEX_FUND = Product(
    isin="XX0000000001",
    name="Indexa MSCI World UCITS ETF",
    issuer="Indexa",
    product_class=ProductClass.INDEX_FUND,
    tracked_index="MSCI World",
    risk_indicator=4,
    description="Indexfonds, der den MSCI World nachbildet.",
    ter=Decimal("0.20"),
)
MANAGED_FUND = Product(
    isin="XX0000000101",
    name="BlauGlobal",
    issuer="Blau Invest",
    product_class=ProductClass.MANAGED_EQUITY_FUND,
    risk_indicator=4,
    description="Aktiv gemanagter Aktienfonds, der weltweit investiert.",
    ter=Decimal("1.45"),
)


PERSONAS = personas(START)


@dataclass
class FakeWallet:
    revoked: set[str] = field(default_factory=set)
    notifications: list[tuple[str, str]] = field(default_factory=list)
    requests: list[ConfirmationRequest] = field(default_factory=list)

    async def release_customer_data(self, mandate_token: str) -> CustomerData:
        claims = jwt.decode(mandate_token, options={"verify_signature": False})
        return PERSONAS[claims["sub"]]

    async def is_revoked(self, mandate_id: str) -> bool:
        return mandate_id in self.revoked

    async def notify(self, customer_id: str, message: str) -> None:
        self.notifications.append((customer_id, message))

    async def request_confirmation(self, request: ConfirmationRequest) -> None:
        self.requests.append(request)

    async def withdraw_confirmation_request(self, subject_id: str) -> None:
        self.requests = [r for r in self.requests if r.subject_id != subject_id]


class FakeScreening:
    async def screen(self, identity: Identity) -> ScreeningResult:
        return ScreeningResult(
            pep_hit=identity.family_name in PEP_FAMILY_NAMES, sanctions_hit=False
        )


@dataclass
class FakeDepotSystem:
    depots: list[str] = field(default_factory=list)
    executed_orders: list[str] = field(default_factory=list)

    async def open_depot(self, case: Case) -> str:
        number = f"DEPOT-{len(self.depots) + 1:04d}"
        self.depots.append(number)
        return number

    async def execute_order(self, depot_number: str, order: Order) -> None:
        self.executed_orders.append(order.id)


class FakeCatalog:
    async def find(self, isin: str) -> Product | None:
        return {p.isin: p for p in (INDEX_FUND, MANAGED_FUND)}.get(isin)


class World:
    """Everything a scenario needs, wired like the real system but in memory."""

    def __init__(self) -> None:
        self.now = START
        self._ids = count(1)
        self.wallet_key = generate_private_key()
        self.agent_key = generate_private_key()
        self.wallet = FakeWallet()
        self.depot_system = FakeDepotSystem()
        self.audit = InMemoryAuditLog(clock=self.clock)
        one_time_values = InMemoryOneTimeValues()
        cases = InMemoryCases()
        authorizer = Authorizer(
            provider_id=PROVIDER_ID,
            trusted_wallet_keys=self.trusted_wallet_keys,
            wallet=self.wallet,
            one_time_values=one_time_values,
            audit=self.audit,
            clock=self.clock,
        )
        self.onboarding = OnboardingService(
            provider_name="Blau Invest",
            depot_models=frozenset({"standard"}),
            authorizer=authorizer,
            cases=cases,
            audit=self.audit,
            wallet=self.wallet,
            screening=FakeScreening(),
            depot_system=self.depot_system,
            clock=self.clock,
            new_id=self.new_id,
        )
        self.orders = OrderService(
            authorizer=authorizer,
            trusted_wallet_keys=self.trusted_wallet_keys,
            cases=cases,
            orders=InMemoryOrders(),
            audit=self.audit,
            wallet=self.wallet,
            depot_system=self.depot_system,
            catalog=FakeCatalog(),
            one_time_values=one_time_values,
            clock=self.clock,
            new_id=self.new_id,
        )

    def clock(self) -> datetime:
        return self.now

    def new_id(self) -> str:
        return f"id-{next(self._ids)}"

    def trusted_wallet_keys(self, key_id: str) -> Ed25519PublicKey | None:
        return self.wallet_key.public_key() if key_id == WALLET_KEY_ID else None

    # --- what the customer does in the wallet ---

    def mandate(self, customer_id: str = "anna", **changes: Any) -> Mandate:
        mandate = Mandate(
            id=self.new_id(),
            customer_id=customer_id,
            agent_key=public_key_to_text(self.agent_key.public_key()),
            operations=frozenset({Operation.OPEN_DEPOT, Operation.BUY}),
            providers=None,
            product_classes=frozenset({ProductClass.INDEX_FUND}),
            max_per_order=Decimal("500"),
            max_total=Decimal("1000"),
            data_release=True,
            issued_at=self.now,
            valid_until=self.now + timedelta(days=30),
        )
        return mandate.model_copy(update=changes)

    def sign(self, mandate: Mandate) -> str:
        return issue_mandate(mandate, self.wallet_key, key_id=WALLET_KEY_ID)

    def confirm(self, order: OrderView, customer_id: str = "anna", **changes: Any) -> str:
        assert order.content_hash is not None
        fields: dict[str, Any] = {
            "confirmation_id": self.new_id(),
            "customer_id": customer_id,
            "subject_id": order.order_id,
            "content_hash": order.content_hash,
            "wallet_key": self.wallet_key,
            "key_id": WALLET_KEY_ID,
            "now": self.now,
            "expires_at": self.now + timedelta(minutes=10),
        }
        return issue_confirmation(**(fields | changes))

    # --- what the agent does ---

    def credentials(self, mandate: Mandate, mandate_token: str | None = None) -> AgentCredentials:
        """The mandate plus a fresh proof, as an agent attaches them to every request."""
        return AgentCredentials(
            mandate_token=mandate_token or self.sign(mandate),
            proof_token=issue_agent_proof(
                proof_id=self.new_id(),
                mandate_id=mandate.id,
                audience=PROVIDER_ID,
                agent_key=self.agent_key,
                now=self.now,
            ),
        )

    async def open_depot_for(self, mandate: Mandate) -> str:
        """Run the whole opening and return the case id."""
        case = await self.onboarding.start_case(self.credentials(mandate), "standard")
        await self.onboarding.identify(self.credentials(mandate), case.case_id)
        await self.onboarding.open_depot(self.credentials(mandate), case.case_id)
        return case.case_id

    async def audit_types(self, subject_id: str) -> list[str]:
        return [event.type for event in await self.audit.events(subject_id)]
