"""Products a provider offers."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from artefacts.vocabulary import ProductClass


class Product(BaseModel):
    model_config = ConfigDict(frozen=True)

    isin: str
    name: str
    issuer: str
    product_class: ProductClass
    tracked_index: str | None = None
    """Set for index products; lets an agent match comparable products across providers."""
    ter: Decimal
    """Total expense ratio in percent per year."""
    buy_cost: Decimal = Decimal(0)
    """Front load or order fee when buying, in percent of the amount."""
    sell_cost: Decimal = Decimal(0)
    """Order fee when selling, in percent of the amount."""
    fund_volume_million_eur: Decimal | None = None
    """Size of the fund, a common criterion when products are compared."""
