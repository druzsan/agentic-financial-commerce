"""What a provider offers to agents without any authority: its list of public tools."""

from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from artefacts.keys import generate_private_key
from artefacts.provider_profile import ProviderProfile
from gateway.adapters.mcp_tools import public_server
from gateway.application.offers import SimulationService
from gateway.domain.simulation import PricePoint
from gateway.settings import Seed

SEEDS = Path(__file__).parent.parent.parent / "seed"


class NoPrices:
    async def monthly(self, isin: str) -> Sequence[PricePoint]:
        return []


async def public_tools(seed_file: str) -> set[str]:
    seed = Seed.load(SEEDS / seed_file)
    profile = ProviderProfile(
        provider_id=seed.provider.id,
        name=seed.provider.name,
        colour=seed.provider.colour,
        supervisor=seed.provider.supervisor,
        register_number=seed.provider.register_number,
        public_endpoint="http://provider/public/mcp",
        transaction_endpoint="http://provider/transactions/mcp",
    )
    simulations = SimulationService(products={}, yearly_depot_fee=Decimal(0), prices=NoPrices())
    server = public_server(
        seed, profile, simulations, generate_private_key(), lambda: datetime.now(UTC)
    )
    return {tool.name for tool in await server.list_tools()}


@pytest.mark.parametrize(
    ("seed_file", "simulates"), [("blau.json", True), ("rot.json", False), ("grau.json", True)]
)
async def test_a_provider_offers_the_simulation_only_if_it_chooses_to(
    seed_file: str, simulates: bool
) -> None:
    tools = await public_tools(seed_file)

    assert {"get_provider_profile", "get_provider_portrait", "list_products"} <= tools
    assert ("simulate_portfolio" in tools) is simulates
