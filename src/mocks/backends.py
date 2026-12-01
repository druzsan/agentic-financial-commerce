"""Mocks of systems on the provider's side: screening and the depot system."""

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Header
from pydantic import BaseModel

from artefacts.wallet_data import Identity
from mocks.personas import PEP_FAMILY_NAMES


class ScreeningAnswer(BaseModel):
    pep_hit: bool
    sanctions_hit: bool


class NewDepot(BaseModel):
    case_id: str
    customer_id: str
    depot_model: str


class DepotOrder(BaseModel):
    order_id: str
    isin: str
    side: str
    amount: Decimal


@dataclass
class DepotSystem:
    """Depots and executed orders per provider."""

    depots: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    orders: dict[str, list[DepotOrder]] = field(default_factory=lambda: defaultdict(list))

    def open(self, provider_id: str) -> str:
        number = f"{len(self.depots[provider_id]) + 1:08d}"
        self.depots[provider_id].append(number)
        return number


def backend_router(depot_system: DepotSystem) -> APIRouter:
    router = APIRouter(tags=["provider backends"])

    @router.post("/screening")
    async def screen(identity: Identity) -> ScreeningAnswer:
        return ScreeningAnswer(
            pep_hit=identity.family_name in PEP_FAMILY_NAMES, sanctions_hit=False
        )

    @router.post("/depot-system/depots", status_code=201)
    async def open_depot(body: NewDepot, x_provider_id: Annotated[str, Header()]) -> dict[str, str]:
        return {"depot_number": depot_system.open(x_provider_id)}

    @router.post("/depot-system/depots/{depot_number}/orders", status_code=201)
    async def execute_order(depot_number: str, body: DepotOrder) -> None:
        depot_system.orders[depot_number].append(body)

    @router.get("/depot-system/depots/{depot_number}/orders")
    async def list_orders(depot_number: str) -> list[DepotOrder]:
        return depot_system.orders[depot_number]

    return router
