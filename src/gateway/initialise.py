"""Load the price files of this provider's products into its database.

Run once before the gateway starts, after the migrations:

    alembic upgrade head && python -m gateway.initialise

Safe to repeat: the series of each product is replaced.
"""

import asyncio
import csv
from decimal import Decimal
from pathlib import Path

from sqlalchemy.ext.asyncio import create_async_engine

from gateway.adapters.postgres import PostgresPrices
from gateway.domain.simulation import PricePoint
from gateway.settings import Seed, Settings


def read_price_file(path: Path) -> list[PricePoint]:
    with path.open() as file:
        return [
            PricePoint(day=row["date"], price=Decimal(row["price"])) for row in csv.DictReader(file)
        ]


async def main() -> None:
    settings = Settings()
    seed = Seed.load(settings.seed_file)
    engine = create_async_engine(settings.database_url)
    prices = PostgresPrices(engine)
    for product in seed.products:
        points = read_price_file(settings.prices_dir / f"{product.isin}.csv")
        await prices.replace(product.isin, points)
        print(f"{seed.provider.name}: {len(points)} prices loaded for {product.name}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
