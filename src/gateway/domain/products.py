"""Products a provider offers."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from artefacts.vocabulary import ProductClass


class Product(BaseModel):
    model_config = ConfigDict(frozen=True)

    isin: str
    name: str
    issuer: str
    product_class: ProductClass
    tracked_index: str | None = None
    """Set for index products; lets an agent match comparable products across providers."""
    risk_indicator: int = Field(ge=1, le=7)
    """Summary risk indicator of the Basisinformationsblatt: 1 is the lowest risk, 7 the highest."""
    description: str
    """What the product invests in, in German and in the words of its issuer. States facts
    and recommends nothing; an agent shows it to the customer as it is."""
    ter: Decimal
    """Total expense ratio in percent per year."""
    buy_cost: Decimal = Decimal(0)
    """Front load or order fee when buying, in percent of the amount."""
    sell_cost: Decimal = Decimal(0)
    """Order fee when selling, in percent of the amount."""
    fund_volume_million_eur: Decimal | None = None
    """Size of the fund, a common criterion when products are compared."""
