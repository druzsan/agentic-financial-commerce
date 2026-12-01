"""Configuration of one gateway instance.

The same code serves every provider. What makes an instance "Blau Invest" is its seed file and
its environment.
"""

import json
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

from gateway.domain.products import Product


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="GATEWAY_")

    seed_file: Path
    prices_dir: Path
    """Directory with one price file per product, used to initialise the database."""
    database_url: str
    mocks_url: str
    """Where wallet, screening and depot system are reached."""
    public_url: str
    """How agents and the wallet reach this gateway."""
    signing_key_label: str | None = None
    """Label of the demo signing key; defaults to the one the trust register expects."""
    ui_origins: str = "http://localhost:8080,http://localhost:5173"
    """Addresses of the user interface, comma-separated; only these may call from a browser."""


class ProviderInfo(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    colour: str
    supervisor: str
    register_number: str


class About(BaseModel):
    """How the provider presents itself: a summary a person can be quoted, then key figures."""

    model_config = ConfigDict(frozen=True)

    summary: str
    """Two or three sentences in German, written to be quoted to a customer."""
    founded: int
    customers_million: Decimal
    assets_billion_eur: Decimal
    client_groups: str
    partner_banks: int | None


class DepotModel(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    description: str
    opening_fee: Decimal
    yearly_fee: Decimal


class Seed(BaseModel):
    """Everything provider-specific: who it is and what it offers."""

    model_config = ConfigDict(frozen=True)

    provider: ProviderInfo
    about: About
    depot_models: tuple[DepotModel, ...]
    products: tuple[Product, ...]
    simulation: bool = True
    """Whether the provider offers the portfolio simulation. Without it, it publishes its
    conditions and products only."""

    def product(self, isin: str) -> Product | None:
        return next((product for product in self.products if product.isin == isin), None)

    def depot_model(self, model_id: str | None = None) -> DepotModel:
        """The named depot model, or the first one."""
        return next((m for m in self.depot_models if m.id == model_id), self.depot_models[0])

    @classmethod
    def load(cls, path: Path) -> "Seed":
        return cls.model_validate(json.loads(path.read_text()))
