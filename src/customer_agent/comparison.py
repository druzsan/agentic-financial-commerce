"""Comparing providers and products from the providers' own public data.

The agent collects what each verified provider publishes. A comparison is then a choice of
providers and of products at each of them: one product in several depots, several products in
one depot, or several products in several depots.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Literal

from customer_agent.provider_client import call, connect
from customer_agent.trust import VerifiedProvider, accept

type Focus = Literal["all", "index_funds", "managed_funds"]
"""The kind of product a comparison is about."""

type Product = dict[str, Any]
"""A product as a provider publishes it: name, class, tracked index and that provider's costs."""

INDEX_FUND = "index_fund"
MAIN_INDEX = "MSCI World"
"""The index taken where the customer names none."""
MAX_LINES = 8
"""How many lines a chart can hold and still be read; also the number of colours for them."""
SIMULATION_TOOL = "simulate_portfolio"


@dataclass(frozen=True)
class Offer:
    """What one provider publishes about itself."""

    provider: VerifiedProvider
    portrait: dict[str, Any]
    """How the provider presents itself; signed by it and meant to be quoted."""
    depot: dict[str, Any]
    products: list[Product]
    simulates: bool = True
    """Whether the provider offers the portfolio simulation: signed figures on what payments
    would have become after its costs. Without it, only its conditions are known."""

    @property
    def name(self) -> str:
        return self.provider.profile.name

    def cheapest(self, tracked_index: str) -> Product | None:
        """The index product with the lowest total of purchase and ongoing costs per year."""
        candidates = [p for p in self.products if p.get("tracked_index") == tracked_index]
        return min(candidates, key=_yearly_cost, default=None)

    def by_isin(self, isin: str) -> Product | None:
        return next((p for p in self.products if p["isin"] == isin), None)


@dataclass(frozen=True)
class Line:
    """One product in one depot: the unit that is simulated and drawn."""

    offer: Offer
    product: Product


type Choice = list[tuple[Offer, list[Product]]]
"""The products chosen at each provider."""


def _yearly_cost(product: Product) -> Decimal:
    """Purchase costs count fully here; that fits a savings plan, where every rate is a purchase."""
    return Decimal(product["ter"]) + Decimal(product["buy_cost"])


def _is_index(product: Product) -> bool:
    return bool(product["product_class"] == INDEX_FUND)


async def collect(provider: VerifiedProvider) -> Offer:
    async with connect(provider.profile.public_endpoint) as client:
        attested = await call(client, "get_provider_portrait")
        depots = await call(client, "list_depot_models")
        products = await call(client, "list_products")
        # What a provider offers is what its list of tools says.
        tools = {tool.name for tool in (await client.list_tools()).tools}
    portrait = accept(provider, attested["portrait"], attested["attestation"])
    return Offer(provider, portrait, depots[0], products, SIMULATION_TOOL in tools)


async def simulate(offer: Offer, positions: list[dict[str, str]], years: int) -> dict[str, Any]:
    """Ask the provider for a simulation and accept it only with a valid signature."""
    async with connect(offer.provider.profile.public_endpoint) as client:
        attested = await call(client, SIMULATION_TOOL, positions=positions, years=years)
    return accept(offer.provider, attested["report"], attested["attestation"])


# --- choosing what to compare --------------------------------------------------------------


def named(offers: list[Offer], terms: Sequence[str]) -> list[Offer]:
    """The providers the terms name, in full or in part; all providers without terms."""
    if not terms:
        return offers
    wanted = [term.lower().strip() for term in terms]
    return [
        offer
        for offer in offers
        if any(
            term and (term in offer.name.lower() or offer.name.lower() in term) for term in wanted
        )
    ]


def matching(offer: Offer, focus: Focus, terms: Sequence[str]) -> list[Product]:
    """The products of a provider that fit the focus and, if any are given, one of the terms.

    A term is a product name, a part of one such as the issuer, or an index. A term that is a
    product's full name selects that product alone.
    """
    in_focus = [
        product
        for product in offer.products
        if focus == "all" or _is_index(product) == (focus == "index_funds")
    ]
    if not terms:
        return in_focus
    chosen: set[str] = set()
    for term in terms:
        exact = [p for p in in_focus if _words(p["name"]) == _words(term)]
        loose = [p for p in in_focus if _fits(term, p)]
        chosen.update(product["isin"] for product in exact or loose)
    return [product for product in in_focus if product["isin"] in chosen]


def _fits(term: str, product: Product) -> bool:
    """Every word of the term begins a word of the product's name or index, or the reverse.

    So "Indexa MSCI World ETF" finds the "Indexa MSCI World UCITS ETF", and "ETFs" finds an ETF.
    """
    known = _words(f"{product['name']} {product.get('tracked_index') or ''}")
    wanted = _words(term)
    return bool(wanted) and all(
        any(word.startswith(part) or (len(word) >= 3 and part.startswith(word)) for word in known)
        for part in wanted
    )


def _words(text: str) -> list[str]:
    return re.findall(r"[a-zäöüß0-9]+", text.lower())


def known(offers: list[Offer], term: str) -> bool:
    """Whether a term names a provider or a product of one of them."""
    products = [product for offer in offers for product in offer.products]
    return bool(named(offers, [term])) or any(_fits(term, product) for product in products)


def mentioned(text: str, offers: list[Offer]) -> tuple[list[str], list[str]]:
    """The providers and products a sentence names, for running without a language model.

    A product named in full counts alone; otherwise an index named in the sentence counts.
    """
    lowered = text.lower()
    providers = [
        offer.name
        for offer in offers
        if re.search(rf"\b{re.escape(offer.name.split()[0].lower())}\b", lowered)
    ]
    products = {p["name"] for offer in offers for p in offer.products}
    full_names = sorted(name for name in products if name.lower() in lowered)
    tracked = {p["tracked_index"] for o in offers for p in o.products if p.get("tracked_index")}
    return providers, full_names or sorted(index for index in tracked if index.lower() in lowered)


def exclusive(offers: list[Offer]) -> set[str]:
    """The products that exactly one provider offers, by ISIN."""
    counts: dict[str, int] = {}
    for offer in offers:
        for product in offer.products:
            counts[product["isin"]] = counts.get(product["isin"], 0) + 1
    return {isin for isin, count in counts.items() if count == 1}


def common_product(catalogues: Sequence[Sequence[Product]]) -> Product | None:
    """A product found in every catalogue, so that only the providers' costs differ.

    Comparing each provider's own cheapest product would mix up two things: what the provider
    charges, and how two different products happened to perform.
    """
    everywhere = set.intersection(*({p["isin"] for p in products} for products in catalogues))
    candidates = [product for product in catalogues[0] if product["isin"] in everywhere]
    return min(
        candidates,
        key=lambda p: (p.get("tracked_index") != MAIN_INDEX, Decimal(p["ter"])),
        default=None,
    )


def lines(choice: Choice) -> list[Line]:
    return [Line(offer, product) for offer, products in choice for product in products]


def representatives(choice: Choice) -> list[list[Line]]:
    """One line per provider, for a choice too large to draw in full; one chart per kind.

    For index funds a product that every provider offers, or else each provider's cheapest.
    Managed funds exist only at their own provider: one equity fund of each.
    """
    charts: list[list[Line]] = []
    index_funds = [
        (offer, found)
        for offer, products in choice
        if (found := [product for product in products if _is_index(product)])
    ]
    if index_funds:
        shared = common_product([products for _, products in index_funds])
        charts.append(
            [
                Line(
                    offer,
                    next(p for p in products if p["isin"] == shared["isin"])
                    if shared
                    else min(products, key=_yearly_cost),
                )
                for offer, products in index_funds
            ]
        )
    managed = [
        Line(offer, min(found, key=lambda p: p["product_class"] != "managed_equity_fund"))
        for offer, products in choice
        if (found := [product for product in products if not _is_index(product)])
    ]
    if managed:
        charts.append(managed)
    return charts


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
