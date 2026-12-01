"""Comparing providers from their own public data.

The agent collects what each verified provider publishes and puts it side by side: depot costs,
comparable index products with their costs, products only one provider has, and what the same
portfolio would have become at each of them.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from customer_agent.provider_client import call, connect
from customer_agent.trust import VerifiedProvider, verify_report


@dataclass(frozen=True)
class Offer:
    """What one provider publishes about itself."""

    provider: VerifiedProvider
    depot: dict[str, Any]
    products: list[dict[str, Any]]

    @property
    def name(self) -> str:
        return self.provider.profile.name

    def cheapest(self, tracked_index: str) -> dict[str, Any] | None:
        """The index product with the lowest total of purchase and ongoing costs per year."""
        candidates = [p for p in self.products if p.get("tracked_index") == tracked_index]
        return min(candidates, key=_yearly_cost, default=None)

    def of_class(self, product_class: str) -> dict[str, Any] | None:
        return next((p for p in self.products if p["product_class"] == product_class), None)

    def by_isin(self, isin: str) -> dict[str, Any] | None:
        return next((p for p in self.products if p["isin"] == isin), None)


def _yearly_cost(product: dict[str, Any]) -> Decimal:
    """Purchase costs count fully here; that fits a savings plan, where every rate is a purchase."""
    return Decimal(product["ter"]) + Decimal(product["buy_cost"])


async def collect(provider: VerifiedProvider) -> Offer:
    async with connect(provider.profile.public_endpoint) as client:
        depots = await call(client, "list_depot_models")
        products = await call(client, "list_products")
    return Offer(provider, depots[0], products)


async def simulate(offer: Offer, positions: list[dict[str, str]], years: int) -> dict[str, Any]:
    """Ask the provider for a simulation and accept it only with a valid signature."""
    async with connect(offer.provider.profile.public_endpoint) as client:
        attested = await call(client, "simulate_portfolio", positions=positions, years=years)
    return verify_report(offer.provider, attested)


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


def unique_products(offers: list[Offer]) -> dict[str, list[str]]:
    """Products that exactly one provider offers, per provider."""
    counts: dict[str, int] = {}
    for offer in offers:
        for product in offer.products:
            counts[product["isin"]] = counts.get(product["isin"], 0) + 1
    return {
        offer.name: [p["name"] for p in offer.products if counts[p["isin"]] == 1]
        for offer in offers
    }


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


def offers_table(offers: list[Offer]) -> str:
    header = ["", *(offer.name for offer in offers)]
    rows = [
        ["Depoteröffnung", *(euro(o.depot["opening_fee"]) for o in offers)],
        ["Depotführung pro Jahr", *(euro(o.depot["yearly_fee"]) for o in offers)],
    ]
    for tracked_index in indices(offers):
        best = [offer.cheapest(tracked_index) for offer in offers]
        rows += [
            [f"{tracked_index}: Produkt", *(p["name"] if p else "nicht im Angebot" for p in best)],
            ["  laufende Kosten (TER)", *(percent(p["ter"]) if p else "" for p in best)],
            ["  Kaufkosten", *(percent(p["buy_cost"]) if p else "" for p in best)],
            ["  Verkaufskosten", *(percent(p["sell_cost"]) if p else "" for p in best)],
        ]
    return table(header, rows)


def unique_lines(offers: list[Offer]) -> str:
    unique = unique_products(offers)
    return "\n".join(
        f"Nur bei {offer.name}: {', '.join(unique[offer.name]) or 'keine'}" for offer in offers
    )


def simulations_table(
    names: list[str], products: list[str | None], reports: list[dict[str, Any] | None]
) -> str:
    def cell(report: dict[str, Any] | None, pick: Any) -> str:
        return euro(pick(report["simulation"])) if report else ""

    rows = [
        ["Produkt", *(product or "nicht im Angebot" for product in products)],
        ["Einzahlungen", *(cell(r, lambda s: s["summary"]["contributions"]) for r in reports)],
        ["Endwert", *(cell(r, lambda s: s["summary"]["end_value"]) for r in reports)],
        ["Kaufkosten", *(cell(r, lambda s: s["costs"]["purchase"]) for r in reports)],
        ["Depotgebühren", *(cell(r, lambda s: s["costs"]["depot"]) for r in reports)],
        ["Ergebnis nach Kosten", *(cell(r, lambda s: s["summary"]["result"]) for r in reports)],
    ]
    return table(["", *names], rows)
