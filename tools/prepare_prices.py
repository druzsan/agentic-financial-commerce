"""Prepare the monthly price series of the fictional products.

The series are derived from public chart data of real index products, so that they behave like
real markets, and then changed so that they are not the data of any real product:

- every series gets random noise on its monthly returns,
- managed funds additionally get a cost drag and a larger deviation from their basis,
- every series is rescaled to start at 100.

Open-ended real estate funds have no listed basis; their series is generated.

The result is written to ``seed/prices/<ISIN>.csv`` and committed. This script documents how
the files were made and is not needed to run the prototype.

Run with:  uv run --group data python tools/prepare_prices.py
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import justetf_scraping
import numpy as np
import pandas as pd

OUTPUT = Path(__file__).parent.parent / "seed" / "prices"
MONTHS = 120
LAST_MONTH = "2026-11-30"

# Real products used as basis. Accumulating share classes, or dividends reinvested.
WORLD_A = "IE00B4L5Y983"
WORLD_B = "IE00BJ0KDQ92"
WORLD_C = "IE00B4X9L533"
EMERGING_A = "IE00BKM4GZ66"
EMERGING_B = "IE00B5SSQT16"
GERMANY = "DE0005933931"
EURO_BONDS = "IE00B4WXJJ64"


@dataclass(frozen=True)
class Recipe:
    isin: str
    name: str
    basis: dict[str, float]
    """Real series and their weights; empty for a generated series."""
    noise: float
    """Standard deviation of the noise added to each monthly return."""
    yearly_drag: float = 0.0
    """Extra yearly costs of a managed fund compared with its basis, as a fraction."""
    yearly_growth: float = 0.0
    """Growth of a generated series, as a fraction per year."""


RECIPES = (
    Recipe("XX0000000001", "Indexa MSCI World UCITS ETF", {WORLD_A: 1.0}, noise=0.003),
    Recipe("XX0000000002", "Trackwell MSCI World UCITS ETF", {WORLD_B: 1.0}, noise=0.003),
    Recipe("XX0000000003", "Indexa MSCI Emerging Markets UCITS ETF", {EMERGING_A: 1.0}, 0.004),
    Recipe("XX0000000004", "Trackwell MSCI Emerging Markets UCITS ETF", {EMERGING_B: 1.0}, 0.004),
    Recipe("XX0000000101", "BlauGlobal", {WORLD_A: 1.0}, noise=0.010, yearly_drag=0.0125),
    Recipe(
        "XX0000000102",
        "BlauBalance",
        {WORLD_A: 0.5, EURO_BONDS: 0.5},
        noise=0.006,
        yearly_drag=0.0110,
    ),
    Recipe("XX0000000103", "BlauImmo Deutschland", {}, noise=0.0012, yearly_growth=0.024),
    Recipe("XX0000000201", "Rot-Weltchampions", {WORLD_B: 1.0}, noise=0.011, yearly_drag=0.0130),
    Recipe("XX0000000202", "RotFonds Deutschland", {GERMANY: 1.0}, noise=0.009, yearly_drag=0.0125),
    Recipe("XX0000000203", "Rot-Immobilien Europa", {}, noise=0.0015, yearly_growth=0.021),
    Recipe("XX0000000204", "Rot MSCI World UCITS ETF", {WORLD_C: 1.0}, noise=0.003),
)


def monthly_returns(isin: str) -> pd.Series:
    """Month-end returns of a real series over the period, dividends reinvested."""
    chart = justetf_scraping.load_chart(isin)
    month_ends = chart["quote_with_reinvested_dividends"].resample("ME").last()
    returns = month_ends.pct_change().loc[:LAST_MONTH].tail(MONTHS)
    if len(returns) < MONTHS or returns.isna().any():
        raise ValueError(f"{isin}: history is shorter than {MONTHS} months")
    return returns


def random_generator(isin: str) -> np.random.Generator:
    """A generator seeded from the ISIN, so that every run produces the same files."""
    return np.random.default_rng(int(hashlib.sha256(isin.encode()).hexdigest()[:16], 16))


def prices(recipe: Recipe, real: dict[str, pd.Series]) -> pd.Series:
    if recipe.basis:
        returns = sum(real[isin] * weight for isin, weight in recipe.basis.items())
    else:
        index = next(iter(real.values())).index
        returns = pd.Series((1 + recipe.yearly_growth) ** (1 / 12) - 1, index=index)
    noise = random_generator(recipe.isin).normal(0.0, recipe.noise, len(returns))
    returns = returns + noise - recipe.yearly_drag / 12
    series = 100 * (1 + returns).cumprod()
    start = pd.Series([100.0], index=[series.index[0] - pd.offsets.MonthEnd(1)])
    return pd.concat([start, series]).round(4)


def main() -> None:
    needed = {isin for recipe in RECIPES for isin in recipe.basis}
    real = {isin: monthly_returns(isin) for isin in sorted(needed)}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for recipe in RECIPES:
        series = prices(recipe, real)
        frame = series.rename("price").rename_axis("date").reset_index()
        frame["date"] = frame["date"].dt.date
        frame.to_csv(OUTPUT / f"{recipe.isin}.csv", index=False)
        yearly = (series.iloc[-1] / 100) ** (12 / MONTHS) - 1
        print(f"{recipe.isin}  {recipe.name:45s} {len(series)} rows  {yearly:6.2%} p.a.")


if __name__ == "__main__":
    main()
