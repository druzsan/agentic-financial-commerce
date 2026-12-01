"""Historical simulation of a simple portfolio at one provider.

A pure function: the same input always gives the same output, nothing is stored, and no
personal data is involved. It answers "what would these positions have become here, with the
costs of this provider?" and makes no forecast.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict, Field

from gateway.domain.products import Product

MONTHS_PER_YEAR = 12
CENT = Decimal("0.01")


class PricePoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    day: date
    price: Decimal


class Position(BaseModel):
    """One line of the portfolio: a product with a one-off amount, a monthly rate, or both."""

    model_config = ConfigDict(frozen=True)

    isin: str
    one_off: Decimal = Field(default=Decimal(0), ge=0)
    monthly: Decimal = Field(default=Decimal(0), ge=0)


class MonthValue(BaseModel):
    model_config = ConfigDict(frozen=True)

    month: date
    contributions: Decimal
    """Everything paid in up to this month."""
    value: Decimal
    """Market value of the holdings at the end of this month."""


class Costs(BaseModel):
    model_config = ConfigDict(frozen=True)

    purchase: Decimal
    """Front loads and order fees, taken from the amounts paid in."""
    depot: Decimal
    """Depot fees over the whole period, paid separately."""
    product: Decimal
    """Ongoing product costs. Already contained in the prices, shown for transparency."""


class Summary(BaseModel):
    model_config = ConfigDict(frozen=True)

    contributions: Decimal
    end_value: Decimal
    result: Decimal
    """End value minus contributions minus depot fees."""
    result_percent: Decimal


class Simulation(BaseModel):
    model_config = ConfigDict(frozen=True)

    years: int
    series: tuple[MonthValue, ...]
    costs: Costs
    summary: Summary
    unavailable: tuple[str, ...]
    """Requested products this provider does not offer. They are left out, not replaced."""


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def simulate(
    positions: Sequence[Position],
    years: int,
    *,
    products: Mapping[str, Product],
    prices: Mapping[str, Sequence[PricePoint]],
    yearly_depot_fee: Decimal,
) -> Simulation:
    """Replay the last ``years`` years month by month.

    At the start of every month the monthly rates are invested (in the first month also the
    one-off amounts), reduced by the purchase costs. At the end of every month the holdings are
    valued at that month's price.
    """
    months = years * MONTHS_PER_YEAR
    available = [
        p for p in positions if p.isin in products and len(prices.get(p.isin, ())) > months
    ]
    unavailable = tuple(p.isin for p in positions if p not in available)
    history = {p.isin: prices[p.isin][-(months + 1) :] for p in available}

    units = {position.isin: Decimal(0) for position in available}
    contributions = purchase_costs = product_costs = Decimal(0)
    series: list[MonthValue] = []

    for month in range(months):
        value = Decimal(0)
        for position in available:
            product = products[position.isin]
            start, end = history[position.isin][month], history[position.isin][month + 1]
            paid_in = position.monthly + (position.one_off if month == 0 else 0)
            cost = paid_in * product.buy_cost / 100
            units[position.isin] += (paid_in - cost) / start.price
            contributions += paid_in
            purchase_costs += cost

            holding = units[position.isin] * end.price
            product_costs += holding * product.ter / 100 / MONTHS_PER_YEAR
            value += holding
        if available:
            month_end = history[available[0].isin][month + 1].day
            series.append(
                MonthValue(month=month_end, contributions=cents(contributions), value=cents(value))
            )

    end_value = series[-1].value if series else Decimal(0)
    depot_costs = yearly_depot_fee * years if available else Decimal(0)
    result = end_value - contributions - depot_costs
    return Simulation(
        years=years,
        series=tuple(series),
        costs=Costs(
            purchase=cents(purchase_costs), depot=cents(depot_costs), product=cents(product_costs)
        ),
        summary=Summary(
            contributions=cents(contributions),
            end_value=end_value,
            result=cents(result),
            result_percent=cents(result / contributions * 100) if contributions else Decimal(0),
        ),
        unavailable=unavailable,
    )
