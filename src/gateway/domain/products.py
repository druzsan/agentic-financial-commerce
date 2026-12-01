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
