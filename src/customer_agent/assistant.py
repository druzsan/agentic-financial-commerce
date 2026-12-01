"""What the customer's agent can do, whoever drives it: a script, the chat view, a language model.

Every action returns blocks of structured content. A user interface renders them as tables and
charts, the command line as text. The agent keeps no personal data: identity data and
declarations go from the wallet to the provider, never through here.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import BaseModel, Field

from artefacts.keys import public_key_to_text
from customer_agent import comparison
from customer_agent.comparison import Offer
from customer_agent.provider_client import MandateAuth, ToolRefused, call, connect
from customer_agent.trust import NotTrusted, listings, verify

INDEX = "MSCI World"
YEARS = 10

# --- blocks: the structured content of a reply ---------------------------------------------


class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    text: str


class VerificationItem(BaseModel):
    name: str
    endpoint: str
    trusted: bool
    detail: str
    """Register number of a verified provider, or the reason for discarding the listing."""


class VerificationBlock(BaseModel):
    type: Literal["verification"] = "verification"
    items: list[VerificationItem]


class Fact(BaseModel):
    label: str
    value: str


class Portrait(BaseModel):
    name: str
    colour: str
    summary: str
    """The provider in its own words, signed by it; shown as a quotation."""
    facts: list[Fact]


class PortraitBlock(BaseModel):
    type: Literal["portraits"] = "portraits"
    providers: list[Portrait]


class ProductCell(BaseModel):
    name: str
    ter: Decimal
    buy_cost: Decimal
    sell_cost: Decimal
    fund_volume_million_eur: Decimal | None = None


class ProviderColumn(BaseModel):
    name: str
    colour: str
    opening_fee: Decimal
    yearly_fee: Decimal


class ComparisonRow(BaseModel):
    label: str
    hint: str
    cells: list[list[ProductCell]]
    """The products of each provider for this row, in the order of the columns."""


class LeftOut(BaseModel):
    name: str
    reason: str


class ComparisonBlock(BaseModel):
    type: Literal["comparison"] = "comparison"
    providers: list[ProviderColumn]
    rows: list[ComparisonRow]
    left_out: list[LeftOut]
    """Verified providers that do not offer what was asked for."""


class SimulationEntry(BaseModel):
    provider: str
    colour: str
    product: str | None
    simulation: dict[str, Any] | None
    """Series, costs and summary as signed by the provider; None if it has no such product."""

    @property
    def result(self) -> Decimal | None:
        return Decimal(self.simulation["summary"]["result"]) if self.simulation else None


class SimulationBlock(BaseModel):
    type: Literal["simulation"] = "simulation"
    title: str
    entries: list[SimulationEntry]
    notices: list[str]

    def best_provider(self) -> str:
        """The provider with the highest result after costs."""
        results = [(entry.result, entry.provider) for entry in self.entries if entry.result]
        return max(results)[1]


class CaseBlock(BaseModel):
    type: Literal["case"] = "case"
    provider: str
    colour: str
    status: str
    notes: list[str]
    depot_number: str | None


class OrderBlock(BaseModel):
    type: Literal["order"] = "order"
    provider: str
    colour: str
    product: str
    side: str
    amount: Decimal
    status: str
    reasons: list[str]


type Block = Annotated[
    TextBlock
    | VerificationBlock
    | PortraitBlock
    | ComparisonBlock
    | SimulationBlock
    | CaseBlock
    | OrderBlock,
    Field(discriminator="type"),
]


class Reply(BaseModel):
    blocks: list[Block]
    suggestions: list[str] = []
    """What the customer might want to say next."""


# --- understanding a request ---------------------------------------------------------------


type Focus = Literal["all", "index_funds", "managed_funds"]
"""What a comparison is about. It decides which providers and products appear at all."""

CLASS_NAMES = {
    "managed_equity_fund": "Gemanagte Aktienfonds",
    "mixed_fund": "Mischfonds",
    "real_estate_fund": "Immobilienfonds",
}


@dataclass(frozen=True)
class Intent:
    kind: Literal["compare", "open", "buy", "sell", "status", "unknown"]
    amount: Decimal | None = None
    focus: Focus = "all"


def interpret(text: str) -> Intent:
    """Map a sentence to an action by keywords, for running without a language model."""
    lowered = text.lower()
    number = re.search(r"\d+(?:[.,]\d+)?", lowered)
    amount = Decimal(number.group().replace(",", ".")) if number else None
    if "verkauf" in lowered:
        return Intent("sell", amount)
    if "kauf" in lowered:
        return Intent("buy", amount)
    if "eröffne" in lowered or "depot bei" in lowered:
        return Intent("open")
    if any(word in lowered for word in ("vergleich", "anbieter", "welche")):
        if any(word in lowered for word in ("gemanagt", "aktiv", "eigene")):
            return Intent("compare", focus="managed_funds")
        if any(word in lowered for word in ("index", "etf", "msci")):
            return Intent("compare", focus="index_funds")
        return Intent("compare")
    if "status" in lowered or "stand" in lowered:
        return Intent("status")
    return Intent("unknown")


# --- the agent -----------------------------------------------------------------------------


@dataclass
class Assistant:
    customer: str
    mocks_url: str
    """Where wallet, trust register and directory are reached."""
    agent_key: Ed25519PrivateKey
    offers: list[Offer] = field(default_factory=list)
    chosen: Offer | None = None
    case: dict[str, Any] | None = None
    orders: dict[str, str] = field(default_factory=dict)
    """Order id to product name, for the orders placed in this conversation."""
    introduced: set[str] = field(default_factory=set)
    """Providers whose portrait was already shown in this conversation."""
    _auth: MandateAuth | None = None

    async def handle(self, text: str) -> Reply:
        """Carry out what the customer asked for; a refusal of a provider becomes an answer."""
        try:
            return await self._dispatch(text)
        except ToolRefused as refusal:
            return Reply(blocks=[TextBlock(text=f"Der Anbieter hat abgelehnt: {refusal}")])

    async def _dispatch(self, text: str) -> Reply:
        intent = interpret(text)
        if intent.kind == "compare":
            return await self.compare(intent.focus)
        if intent.kind == "open":
            return await self.open_depot(text)
        if intent.kind in ("buy", "sell"):
            return await self.order(intent.kind, intent.amount, text)
        if intent.kind == "status":
            return await self.status()
        return Reply(
            blocks=[
                TextBlock(
                    text="Ich kann Depots vergleichen, ein Depot für Sie eröffnen und Fonds "
                    "kaufen oder verkaufen. Womit soll ich anfangen?"
                )
            ],
            suggestions=[
                "Vergleiche Depots für einen Sparplan",
                "Welche Anbieter haben gemanagte Fonds?",
            ],
        )

    # --- scenario 1: find, verify, compare; no personal data involved ---

    async def find_providers(self) -> VerificationBlock:
        """Find providers in the directory and keep only those the trust register confirms."""
        self.offers, items = [], []
        for listing in await listings(self.mocks_url):
            try:
                provider = await verify(listing, self.mocks_url)
            except NotTrusted as reason:
                items.append(
                    VerificationItem(
                        name=listing.name,
                        endpoint=listing.endpoint,
                        trusted=False,
                        detail=str(reason),
                    )
                )
                continue
            self.offers.append(await comparison.collect(provider))
            items.append(
                VerificationItem(
                    name=provider.profile.name,
                    endpoint=listing.endpoint,
                    trusted=True,
                    detail=f"Register {provider.profile.register_number}",
                )
            )
        return VerificationBlock(items=items)

    async def compare(self, focus: Focus = "all") -> Reply:
        """Compare what the verified providers offer, limited to what was asked for.

        A question about managed funds leaves out providers without such funds and shows no
        index products; a question about index funds does the opposite.
        """
        blocks: list[Block] = []
        if not self.offers:
            blocks.append(await self.find_providers())

        offers = [offer for offer in self.offers if _offers_what_is_asked(offer, focus)]
        missing = "keine Indexfonds" if focus == "index_funds" else "keine gemanagten Fonds"
        left_out = [
            LeftOut(name=offer.name, reason=f"{missing} im Angebot")
            for offer in self.offers
            if offer not in offers
        ]

        new = [offer for offer in offers if offer.name not in self.introduced]
        if new:
            blocks.append(PortraitBlock(providers=[_portrait(offer) for offer in new]))
            self.introduced.update(offer.name for offer in new)

        rows: list[ComparisonRow] = []
        if focus != "managed_funds":
            rows += [
                ComparisonRow(
                    label=tracked_index,
                    hint="günstigstes Produkt",
                    cells=[_cells([offer.cheapest(tracked_index)]) for offer in offers],
                )
                for tracked_index in comparison.indices(offers)
            ]
        if focus == "managed_funds":
            rows += [
                ComparisonRow(
                    label=name, hint="", cells=[_cells(offer.of_class(code)) for offer in offers]
                )
                for code, name in CLASS_NAMES.items()
                if any(offer.of_class(code) for offer in offers)
            ]
        if focus == "all":
            unique = comparison.unique_products(offers)
            rows.append(
                ComparisonRow(
                    label="Nur hier erhältlich",
                    hint="",
                    cells=[_cells(unique[offer.name]) for offer in offers],
                )
            )
        blocks.append(
            ComparisonBlock(
                providers=[
                    ProviderColumn(
                        name=offer.name,
                        colour=offer.provider.profile.colour,
                        opening_fee=offer.depot["opening_fee"],
                        yearly_fee=offer.depot["yearly_fee"],
                    )
                    for offer in offers
                ],
                rows=rows,
                left_out=left_out,
            )
        )

        findings: list[str] = []
        if focus != "managed_funds":
            # The same product everywhere: the difference in the result is the difference in costs.
            shared = comparison.common_product(offers, INDEX)
            same_product = [offer.by_isin(shared["isin"]) if shared else None for offer in offers]
            savings_plan = await self._simulate(
                f"Sparplan 100 € monatlich, {YEARS} Jahre, gleiches Produkt bei allen Anbietern",
                offers,
                same_product,
                {"monthly": "100"},
            )
            blocks.append(savings_plan)
            findings.append(
                f"Für den Sparplan hat {savings_plan.best_provider()} die geringsten Kosten."
            )
        if focus != "index_funds":
            # Managed funds exist only at their own provider: here the products differ as well.
            funds = [next(iter(offer.of_class("managed_equity_fund")), None) for offer in offers]
            blocks.append(
                await self._simulate(
                    f"Einmalanlage 5.000 € in einen gemanagten Aktienfonds, {YEARS} Jahre",
                    offers,
                    funds,
                    {"one_off": "5000"},
                )
            )
            with_funds = [offer.name for offer in offers if offer.managed_funds]
            findings.append(
                f"Gemanagte Fonds gibt es bei {' und '.join(with_funds)}. Die Fonds sind "
                "verschieden: Ihre Kosten stehen fest, die frühere Wertentwicklung ist keine "
                "Prognose."
            )
        findings.append("Bei welchem Anbieter soll ich ein Depot eröffnen?")
        blocks.append(TextBlock(text=" ".join(findings)))
        return Reply(
            blocks=blocks,
            suggestions=[f"Eröffne ein Depot bei {offer.name}" for offer in offers],
        )

    async def _simulate(
        self,
        title: str,
        offers: list[Offer],
        products: list[dict[str, Any] | None],
        amount: dict[str, str],
    ) -> SimulationBlock:
        entries, notices = [], []
        for offer, product in zip(offers, products, strict=True):
            report = None
            if product:
                positions = [{"isin": product["isin"], **amount}]
                report = await comparison.simulate(offer, positions, YEARS)
                notices = report["notices"]
            entries.append(
                SimulationEntry(
                    provider=offer.name,
                    colour=offer.provider.profile.colour,
                    product=product["name"] if product else None,
                    simulation=report["simulation"] if report else None,
                )
            )
        return SimulationBlock(title=title, entries=entries, notices=notices)

    # --- scenarios 2 to 4: act under the customer's mandate ---

    async def open_depot(self, request: str) -> Reply:
        if not self.offers:
            await self.find_providers()
        named = [offer for offer in self.offers if offer.name.lower() in request.lower()]
        if not named:
            return Reply(
                blocks=[TextBlock(text="Bei welchem Anbieter soll ich das Depot eröffnen?")],
                suggestions=[f"Eröffne ein Depot bei {offer.name}" for offer in self.offers],
            )
        self.chosen, self.case, self.orders = named[0], None, {}
        if await self._mandate() is None:
            return self._ask_for_mandate(request)

        async with self._transactions() as provider:
            case = await call(provider, "start_depot_opening", depot_model=self.chosen.depot["id"])
            self.case = await call(provider, "identify_customer", case_id=case["case_id"])
            if self.case["status"] == "cleared":
                self.case = await call(provider, "open_depot", case_id=case["case_id"])
        return self._case_reply()

    async def order(self, side: str, amount: Decimal | None, request: str) -> Reply:
        if self.chosen is None or self.case is None or self.case["status"] != "opened":
            return Reply(blocks=[TextBlock(text="Dafür brauchen Sie zuerst ein eröffnetes Depot.")])
        if amount is None:
            return Reply(blocks=[TextBlock(text="Für welchen Betrag in Euro?")])
        if await self._mandate() is None:
            return self._ask_for_mandate(request)
        named = [p for p in self.chosen.products if p["name"].lower() in request.lower()]
        product = named[0] if named else self.chosen.cheapest(INDEX)
        assert product is not None

        async with self._transactions() as provider:
            order = await call(
                provider,
                "place_order",
                case_id=self.case["case_id"],
                isin=product["isin"],
                side=side,
                amount=str(amount),
            )
        self.orders[order["order_id"]] = product["name"]
        blocks: list[Block] = [self._order_block(order)]
        if order["status"] == "awaiting_customer":
            blocks.append(
                TextBlock(
                    text="Das Mandat deckt diesen Auftrag nicht ab. Der Anbieter hat Sie in der "
                    "Wallet um Freigabe gebeten."
                )
            )
        return Reply(blocks=blocks, suggestions=["Wie ist der Status?", *self._order_ideas()])

    async def status(self) -> Reply:
        """Ask the provider where case and orders stand, and continue if the way is clear."""
        if self.chosen is None or self.case is None:
            return Reply(blocks=[TextBlock(text="Es läuft noch kein Vorgang.")])
        if await self._mandate() is None:
            return self._ask_for_mandate("Wie ist der Status?")
        async with self._transactions() as provider:
            self.case = await call(provider, "get_case", case_id=self.case["case_id"])
            if self.case["status"] == "cleared":
                self.case = await call(provider, "open_depot", case_id=self.case["case_id"])
            orders = [
                await call(provider, "get_order", order_id=order_id) for order_id in self.orders
            ]
        reply = self._case_reply()
        reply.blocks.extend(self._order_block(order) for order in orders)
        return reply

    # --- helpers ---

    def _transactions(self) -> Any:
        """A connection on which every request carries the mandate and a fresh proof."""
        assert self.chosen is not None and self._auth is not None
        return connect(self.chosen.provider.profile.transaction_endpoint, self._auth)

    async def _mandate(self) -> dict[str, Any] | None:
        """The newest valid mandate the customer issued to this agent in the wallet."""
        async with httpx2.AsyncClient(base_url=self.mocks_url) as http:
            response = await http.get(f"/wallet/customers/{self.customer}/mandates")
            response.raise_for_status()
        own_key = public_key_to_text(self.agent_key.public_key())
        now = datetime.now(UTC)
        usable = [
            issued
            for issued in response.json()
            if not issued["revoked"]
            and issued["mandate"]["agent_key"] == own_key
            and datetime.fromisoformat(issued["mandate"]["valid_until"]) > now
        ]
        if not usable or self.chosen is None:
            self._auth = None
            return None
        newest = max(usable, key=lambda issued: issued["mandate"]["issued_at"])
        self._auth = MandateAuth(
            mandate_token=newest["token"],
            mandate_id=newest["mandate"]["id"],
            provider_id=self.chosen.provider.profile.provider_id,
            agent_key=self.agent_key,
        )
        mandate: dict[str, Any] = newest["mandate"]
        return mandate

    def _ask_for_mandate(self, request: str) -> Reply:
        """Say that a mandate is needed, and offer to repeat the request once it exists."""
        opening = self.case is None and self.chosen is not None
        again = f"Eröffne ein Depot bei {self.chosen.name}" if opening and self.chosen else request
        return Reply(
            blocks=[
                TextBlock(
                    text="Dafür brauche ich Ihr Mandat. Bitte erteilen Sie es in der Wallet: "
                    "was ich tun darf, für welche Produktklassen und bis zu welchem Betrag."
                )
            ],
            suggestions=[again],
        )

    def _case_reply(self) -> Reply:
        assert self.chosen is not None and self.case is not None
        block = CaseBlock(
            provider=self.chosen.name,
            colour=self.chosen.provider.profile.colour,
            status=self.case["status"],
            notes=self.case["notes"],
            depot_number=self.case["depot_number"],
        )
        if self.case["status"] != "opened":
            waiting = self.case["status"] == "in_review"
            return Reply(blocks=[block], suggestions=["Wie ist der Status?"] if waiting else [])
        return Reply(blocks=[block], suggestions=self._order_ideas())

    def _order_ideas(self) -> list[str]:
        """Orders the customer might ask for next: inside the mandate, above it, outside it."""
        assert self.chosen is not None
        product = self.chosen.cheapest(INDEX)
        assert product is not None
        return [
            f"Kaufe für 200 € den {product['name']}",
            f"Kaufe für 900 € den {product['name']}",
            f"Verkaufe für 100 € den {product['name']}",
        ]

    def _order_block(self, order: dict[str, Any]) -> OrderBlock:
        assert self.chosen is not None
        return OrderBlock(
            provider=self.chosen.name,
            colour=self.chosen.provider.profile.colour,
            product=self.orders.get(order["order_id"], order["isin"]),
            side=order["side"],
            amount=order["amount"],
            status=order["status"],
            reasons=order["reasons"],
        )


def _offers_what_is_asked(offer: Offer, focus: Focus) -> bool:
    if focus == "index_funds":
        return bool(offer.index_products)
    if focus == "managed_funds":
        return bool(offer.managed_funds)
    return True


def _cells(products: Sequence[dict[str, Any] | None]) -> list[ProductCell]:
    return [ProductCell.model_validate(product) for product in products if product]


def _portrait(offer: Offer) -> Portrait:
    """The provider's signed self-description, with its key figures written out in German."""
    about = offer.portrait["about"]
    partners = about["partner_banks"]

    def german(number: str) -> str:
        return f"{Decimal(number):f}".replace(".", ",")

    return Portrait(
        name=offer.name,
        colour=offer.provider.profile.colour,
        summary=about["summary"],
        facts=[
            Fact(label="Gegründet", value=str(about["founded"])),
            Fact(label="Kunden", value=f"{german(about['customers_million'])} Mio."),
            Fact(label="Betreutes Vermögen", value=f"{german(about['assets_billion_eur'])} Mrd. €"),
            Fact(label="Kundengruppen", value=about["client_groups"]),
            Fact(label="Partnerbanken", value=f"rund {partners}" if partners else "keine"),
        ],
    )
