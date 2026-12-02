"""Implementations of the outward ports over HTTP.

In the prototype all three talk to the mock service. In production each would be replaced by
the adapter of a real system: a wallet verifier, a screening provider, the depot system.
"""

from dataclasses import dataclass

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from artefacts.keys import public_key_from_text
from artefacts.wallet_data import CustomerData, Identity
from gateway.domain.cases import Case
from gateway.domain.orders import Order
from gateway.domain.products import Product
from gateway.ports import ConfirmationRequest, ScreeningResult
from gateway.settings import Seed


@dataclass(frozen=True)
class RemoteWallet:
    http: httpx2.AsyncClient
    public_url: str
    """Address of this gateway, for the wallet's answers to approval requests."""

    async def trusted_keys(self) -> dict[str, Ed25519PublicKey]:
        response = await self.http.get("/wallet/keys")
        response.raise_for_status()
        return {key_id: public_key_from_text(text) for key_id, text in response.json().items()}

    async def release_customer_data(self, mandate_token: str) -> CustomerData:
        response = await self.http.post(
            "/wallet/presentations", json={"mandate_token": mandate_token}
        )
        response.raise_for_status()
        return CustomerData.model_validate(response.json())

    async def is_revoked(self, mandate_id: str) -> bool:
        response = await self.http.get(f"/wallet/mandates/{mandate_id}/status")
        response.raise_for_status()
        return bool(response.json()["revoked"])

    async def notify(self, customer_id: str, message: str) -> None:
        response = await self.http.post(
            "/wallet/notifications",
            json={"customer_id": customer_id, "message": message},
        )
        response.raise_for_status()

    async def request_confirmation(self, request: ConfirmationRequest) -> None:
        order_url = f"{self.public_url}/orders/{request.subject_id}"
        response = await self.http.post(
            "/wallet/confirmation-requests",
            json=request.model_dump(mode="json")
            | {
                "confirm_url": f"{order_url}/confirmation",
                "decline_url": f"{order_url}/cancellation",
            },
        )
        response.raise_for_status()

    async def withdraw_confirmation_request(self, subject_id: str) -> None:
        response = await self.http.post(
            "/wallet/confirmation-requests/withdrawal", json={"subject_id": subject_id}
        )
        response.raise_for_status()


@dataclass(frozen=True)
class RemoteScreening:
    http: httpx2.AsyncClient

    async def screen(self, identity: Identity) -> ScreeningResult:
        response = await self.http.post("/screening", json=identity.model_dump(mode="json"))
        response.raise_for_status()
        return ScreeningResult.model_validate(response.json())


@dataclass(frozen=True)
class RemoteDepotSystem:
    http: httpx2.AsyncClient

    async def open_depot(self, case: Case) -> str:
        response = await self.http.post(
            "/depot-system/depots",
            json={
                "case_id": case.id,
                "customer_id": case.customer_id,
                "depot_model": case.depot_model,
            },
        )
        response.raise_for_status()
        return str(response.json()["depot_number"])

    async def execute_order(self, depot_number: str, order: Order) -> None:
        response = await self.http.post(
            f"/depot-system/depots/{depot_number}/orders",
            json={
                "order_id": order.id,
                "isin": order.isin,
                "side": order.side.value,
                "amount": str(order.amount),
            },
        )
        response.raise_for_status()


@dataclass(frozen=True)
class SeedCatalog:
    """The product catalogue, read from the seed file of the provider."""

    seed: Seed

    async def find(self, isin: str) -> Product | None:
        return self.seed.product(isin)
