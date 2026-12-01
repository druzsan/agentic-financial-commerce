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
    database_url: str
    mocks_url: str
    """Where wallet, screening and depot system are reached."""
    public_url: str
    """How agents and the wallet reach this gateway."""


class ProviderInfo(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    colour: str
    supervisor: str
    register_number: str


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
    depot_models: tuple[DepotModel, ...]
    products: tuple[Product, ...]

    @classmethod
    def load(cls, path: Path) -> "Seed":
        return cls.model_validate(json.loads(path.read_text()))
