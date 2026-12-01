"""Public offers of the provider: the portfolio simulation."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from gateway.domain.products import Product
from gateway.domain.simulation import Position, Simulation, simulate
from gateway.ports import PriceHistory

MAX_YEARS = 10
MAX_POSITIONS = 10
"""Bounds keep a simulation cheap, however often agents ask."""


@dataclass(frozen=True)
class SimulationService:
    products: Mapping[str, Product]
    yearly_depot_fee: Decimal
    prices: PriceHistory

    async def run(self, positions: Sequence[Position], years: int) -> Simulation:
        if not 1 <= years <= MAX_YEARS:
            raise ValueError(f"years must be between 1 and {MAX_YEARS}")
        if not 1 <= len(positions) <= MAX_POSITIONS:
            raise ValueError(f"between 1 and {MAX_POSITIONS} positions are possible")
        offered = {position.isin for position in positions if position.isin in self.products}
        history = {isin: await self.prices.monthly(isin) for isin in offered}
        return simulate(
            positions,
            years,
            products=self.products,
            prices=history,
            yearly_depot_fee=self.yearly_depot_fee,
        )
