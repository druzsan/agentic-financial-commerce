"""Comparing providers from their own public data.

The agent collects what each verified provider publishes and puts it side by side: depot costs,
comparable index products with their costs, products only one provider has, and what the same
portfolio would have become at each of them.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from customer_agent.provider_client import call, connect
from customer_agent.trust import VerifiedProvider, accept

INDEX_FUND = "index_fund"


@dataclass(frozen=True)
class Offer:
    """What one provider publishes about itself."""

    provider: VerifiedProvider
    portrait: dict[str, Any]
    """How the provider presents itself; signed by it and meant to be quoted."""
    depot: dict[str, Any]
    products: list[dict[str, Any]]

    @property
    def name(self) -> str:
        return self.provider.profile.name

    def cheapest(self, tracked_index: str) -> dict[str, Any] | None:
        """The index product with the lowest total of purchase and ongoing costs per year."""
        candidates = [p for p in self.products if p.get("tracked_index") == tracked_index]
        return min(candidates, key=_yearly_cost, default=None)

    def of_class(self, product_class: str) -> list[dict[str, Any]]:
        return [p for p in self.products if p["product_class"] == product_class]

    @property
    def index_products(self) -> list[dict[str, Any]]:
        return self.of_class(INDEX_FUND)

    @property
    def managed_funds(self) -> list[dict[str, Any]]:
        return [p for p in self.products if p["product_class"] != INDEX_FUND]

    def by_isin(self, isin: str) -> dict[str, Any] | None:
        return next((p for p in self.products if p["isin"] == isin), None)


def _yearly_cost(product: dict[str, Any]) -> Decimal:
    """Purchase costs count fully here; that fits a savings plan, where every rate is a purchase."""
    return Decimal(product["ter"]) + Decimal(product["buy_cost"])


async def collect(provider: VerifiedProvider) -> Offer:
    async with connect(provider.profile.public_endpoint) as client:
        attested = await call(client, "get_provider_portrait")
        depots = await call(client, "list_depot_models")
        products = await call(client, "list_products")
    portrait = accept(provider, attested["portrait"], attested["attestation"])
    return Offer(provider, portrait, depots[0], products)


async def simulate(offer: Offer, positions: list[dict[str, str]], years: int) -> dict[str, Any]:
    """Ask the provider for a simulation and accept it only with a valid signature."""
    async with connect(offer.provider.profile.public_endpoint) as client:
        attested = await call(client, "simulate_portfolio", positions=positions, years=years)
    return accept(offer.provider, attested["report"], attested["attestation"])


def indices(offers: list[Offer]) -> list[str]:
    found = {p["tracked_index"] for o in offers for p in o.products if p.get("tracked_index")}
    return sorted(found)


def common_product(offers: list[Offer], tracked_index: str) -> dict[str, Any] | None:
    """An index product that every provider offers, so that only the providers' costs differ.

    Comparing each provider's own cheapest product would mix up two things: what the provider
    charges, and how two different products happened to perform.
    """
    everywhere = set.intersection(*({p["isin"] for p in offer.products} for offer in offers))
    candidates = [
        p
        for p in offers[0].products
        if p["isin"] in everywhere and p.get("tracked_index") == tracked_index
    ]
    return min(candidates, key=lambda p: Decimal(p["ter"]), default=None)


def unique_products(offers: list[Offer]) -> dict[str, list[dict[str, Any]]]:
    """Products that exactly one provider offers, per provider."""
    counts: dict[str, int] = {}
    for offer in offers:
        for product in offer.products:
            counts[product["isin"]] = counts.get(product["isin"], 0) + 1
    return {offer.name: [p for p in offer.products if counts[p["isin"]] == 1] for offer in offers}


# --- text output, in German ---


def euro(amount: Any) -> str:
    whole, _, cents = f"{Decimal(amount):,.2f}".partition(".")
    return f"{whole.replace(',', '.')},{cents} €"


def percent(value: Any) -> str:
    return f"{Decimal(value):.2f}".replace(".", ",") + " %"


def table(header: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(row[i]) for row in [header, *rows]) for i in range(len(header))]
    lines = [
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True))
        for row in [header, *rows]
    ]
    return "\n".join([lines[0], "  ".join("-" * width for width in widths), *lines[1:]])
