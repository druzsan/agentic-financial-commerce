from collections.abc import Sequence
from datetime import date
from decimal import Decimal

import pytest

from artefacts.vocabulary import ProductClass
from gateway.application.offers import SimulationService
from gateway.domain.products import Product
from gateway.domain.simulation import Position, PricePoint, Simulation, simulate


def a_product(isin: str = "P1", buy_cost: str = "0", ter: str = "0") -> Product:
    return Product(
        isin=isin,
        name=isin,
        issuer="Test",
        product_class=ProductClass.INDEX_FUND,
        risk_indicator=4,
        description="Ein Indexfonds.",
        ter=Decimal(ter),
        buy_cost=Decimal(buy_cost),
    )


def monthly_prices(*prices: int) -> list[PricePoint]:
    """One price per month end, starting in December 2028."""
    points = [PricePoint(day=date(2028, 12, 31), price=Decimal(prices[0]))]
    points += [
        PricePoint(day=date(2029, month, 28), price=Decimal(price))
        for month, price in enumerate(prices[1:], start=1)
    ]
    return points


FLAT = monthly_prices(*[100] * 13)
DOUBLING = monthly_prices(*[100] * 12, 200)


def run(
    positions: Sequence[Position],
    prices: list[PricePoint] = FLAT,
    product: Product | None = None,
    depot_fee: str = "0",
) -> Simulation:
    product = product or a_product()
    return simulate(
        positions,
        years=1,
        products={product.isin: product},
        prices={product.isin: prices},
        yearly_depot_fee=Decimal(depot_fee),
    )


def test_a_one_off_investment_follows_the_price() -> None:
    result = run([Position(isin="P1", one_off=Decimal(1000))], DOUBLING)
    assert result.summary.contributions == Decimal("1000.00")
    assert result.summary.end_value == Decimal("2000.00")
    assert result.summary.result_percent == Decimal("100.00")
    assert len(result.series) == 12
    assert result.series[-1].month == date(2029, 12, 28)


def test_a_savings_plan_pays_in_every_month() -> None:
    result = run([Position(isin="P1", monthly=Decimal(100))])
    assert [point.contributions for point in result.series[:3]] == [100, 200, 300]
    assert result.summary.contributions == Decimal("1200.00")
    assert result.summary.end_value == Decimal("1200.00")


def test_purchase_costs_reduce_what_is_invested() -> None:
    result = run([Position(isin="P1", one_off=Decimal(1000))], product=a_product(buy_cost="5"))
    assert result.costs.purchase == Decimal("50.00")
    assert result.summary.end_value == Decimal("950.00")
    assert result.summary.result == Decimal("-50.00")


def test_depot_fees_reduce_the_result_but_not_the_value() -> None:
    result = run([Position(isin="P1", one_off=Decimal(1000))], depot_fee="12")
    assert result.costs.depot == Decimal("12.00")
    assert result.summary.end_value == Decimal("1000.00")
    assert result.summary.result == Decimal("-12.00")


def test_product_costs_are_reported_for_transparency_only() -> None:
    result = run([Position(isin="P1", one_off=Decimal(1200))], product=a_product(ter="1"))
    assert result.costs.product == Decimal("12.00")
    assert result.summary.end_value == Decimal("1200.00")


def test_unknown_products_are_reported_not_replaced() -> None:
    result = run([Position(isin="P1", one_off=Decimal(100)), Position(isin="OTHER", monthly=1)])
    assert result.unavailable == ("OTHER",)
    assert result.summary.contributions == Decimal("100.00")


def test_a_product_with_too_short_history_is_left_out() -> None:
    result = run([Position(isin="P1", one_off=Decimal(100))], prices=FLAT[:6])
    assert result.unavailable == ("P1",)
    assert result.series == ()
    assert result.costs.depot == 0


class Prices:
    async def monthly(self, isin: str) -> Sequence[PricePoint]:
        return FLAT


@pytest.mark.parametrize(("years", "count"), [(0, 1), (11, 1), (1, 0), (1, 11)])
async def test_requests_outside_the_bounds_are_refused(years: int, count: int) -> None:
    service = SimulationService(
        products={"P1": a_product()}, yearly_depot_fee=Decimal(0), prices=Prices()
    )
    with pytest.raises(ValueError):
        await service.run([Position(isin="P1", monthly=Decimal(1))] * count, years)
