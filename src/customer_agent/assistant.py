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
from customer_agent.comparison import MAIN_INDEX, Choice, Focus, Line, Offer, euro
from customer_agent.provider_client import MandateAuth, ToolRefused, call, connect
from customer_agent.trust import NotTrusted, listings, verify

YEARS = 10
GAP = "…"
"""Stands in a suggested sentence for what only the customer can decide."""
MONTHLY = Decimal(100)
"""The savings rate simulated where the customer names no amount."""

# Colours for lines that stand for products. Providers have their own colours; these are used
# when a provider's colour cannot tell the lines apart. The order keeps neighbours distinguishable
# for colour-blind readers; it is fixed and never continued beyond its end.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
assert len(PALETTE) == comparison.MAX_LINES
STYLES: tuple[Literal["solid", "dashed", "dotted"], ...] = ("solid", "dashed", "dotted")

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
    description: str = ""
    """What the product invests in, as its provider publishes it."""
    risk_indicator: int | None = None
    """Risk indicator of the Basisinformationsblatt, from 1 (lowest) to 7."""
    ter: Decimal
    buy_cost: Decimal
    sell_cost: Decimal
    fund_volume_million_eur: Decimal | None = None
    exclusive: bool = False
    """No other verified provider offers this product."""


class ProviderColumn(BaseModel):
    name: str
    colour: str
    opening_fee: Decimal
    yearly_fee: Decimal


class ComparisonRow(BaseModel):
    label: str
    """What the products of this row have in common: the index they track, or their class."""
    cells: list[list[ProductCell]]
    """The products of each provider for this row, in the order of the columns."""


class LeftOut(BaseModel):
    name: str
    reason: str


class ComparisonBlock(BaseModel):
    type: Literal["comparison"] = "comparison"
    title: str
    providers: list[ProviderColumn]
    rows: list[ComparisonRow]
    left_out: list[LeftOut]
    """Providers that were asked about but do not offer what was asked for."""


class SimulationEntry(BaseModel):
    """One line of a chart: one product in one depot."""

    provider: str
    product: str
    label: str
    """What tells this line from the others: the provider, the product, or both."""
    colour: str
    style: Literal["solid", "dashed", "dotted"] = "solid"
    simulation: dict[str, Any]
    """Series, costs and summary as signed by the provider."""

    @property
    def result(self) -> Decimal:
        return Decimal(self.simulation["summary"]["result"])


class SimulationBlock(BaseModel):
    type: Literal["simulation"] = "simulation"
    title: str
    entries: list[SimulationEntry]
    notices: list[str]

    def best(self) -> SimulationEntry:
        """The line with the highest result after costs."""
        return max(self.entries, key=lambda entry: entry.result)

    def same_product(self) -> bool:
        return len({entry.product for entry in self.entries}) == 1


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
    """What the customer might want to say next. A sentence with gaps is one to complete."""
    proposed: str | None = None
    """The provider the agent proposes, if the providers' data allow a proposal."""


# --- understanding a request ---------------------------------------------------------------


CLASS_NAMES = {
    "index_fund": "Indexfonds",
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
            found = await self._known_providers()
            providers, products = comparison.mentioned(text, self.offers)
            reply = await self.compare(intent.focus, providers, products)
            return reply.model_copy(update={"blocks": [*found, *reply.blocks]})
        if intent.kind == "open":
            return await self.open_depot(text)
        if intent.kind in ("buy", "sell"):
            providers, _ = comparison.mentioned(text, self.offers)
            return await self.order(intent.kind, intent.amount, text, " ".join(providers[:1]))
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
                "Welche Anbieter haben gemanagte Fonds?",
                "Vergleiche alle gemanagten Fonds von Blau Invest",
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

    async def _known_providers(self) -> list[Block]:
        """Look the providers up once per conversation and show how the verification went."""
        return [] if self.offers else [await self.find_providers()]

    async def compare(
        self,
        focus: Focus = "all",
        providers: Sequence[str] = (),
        products: Sequence[str] = (),
        monthly: Decimal | None = None,
        one_off: Decimal | None = None,
    ) -> Reply:
        """Compare products and depots, limited to what was asked for.

        Without providers all verified ones are compared; without products every product in
        focus. Conditions and portraits are shown only for the providers that take part.

        Charts exist only for providers that offer the simulation. If exactly one of several
        providers does, the agent proposes that one: it proposes what it can check.
        """
        blocks = await self._known_providers()
        everyone = ", ".join(offer.name for offer in self.offers)
        unknown = [
            term for term in [*providers, *products] if not comparison.known(self.offers, term)
        ]
        if unknown:
            return _answer(
                blocks,
                f"Unter den geprüften Anbietern und ihren Produkten finde ich nicht: "
                f"{', '.join(unknown)}. Geprüft sind {everyone}. {_catalogue(self.offers)}",
            )
        # A product given where a provider was expected is still what the customer asked about.
        asked = comparison.named(self.offers, providers)
        if providers and not asked:
            asked, products = self.offers, [*providers, *products]
        found = [(offer, comparison.matching(offer, focus, products)) for offer in asked]
        choice: Choice = [(offer, chosen) for offer, chosen in found if chosen]
        if not choice:
            return _answer(blocks, "Dazu finde ich kein Produkt. " + _catalogue(asked))
        offers = [offer for offer, _ in choice]

        new = [offer for offer in offers if offer.name not in self.introduced]
        if new:
            blocks.append(PortraitBlock(providers=[_portrait(offer) for offer in new]))
            self.introduced.update(offer.name for offer in new)

        blocks.append(
            ComparisonBlock(
                title="Vergleich der Depots"
                if len(offers) > 1
                else f"Konditionen bei {offers[0].name}",
                providers=[
                    ProviderColumn(
                        name=offer.name,
                        colour=offer.provider.profile.colour,
                        opening_fee=offer.depot["opening_fee"],
                        yearly_fee=offer.depot["yearly_fee"],
                    )
                    for offer in offers
                ],
                rows=_rows(choice, comparison.exclusive(self.offers)),
                left_out=[
                    LeftOut(name=offer.name, reason=_missing(focus, products))
                    for offer, chosen in found
                    if not chosen
                ],
            )
        )

        # Everything that was asked for, if it fits into one chart; otherwise one line per provider.
        everything = comparison.lines(choice)
        fits = len(everything) <= comparison.MAX_LINES
        charts = [everything] if fits else comparison.representatives(choice)
        charts = [
            drawable
            for chart in charts
            if (drawable := [line for line in chart if line.offer.simulates])
        ]
        if monthly is None and one_off is None:
            monthly = MONTHLY
        simulations = [await self._simulate(chart, monthly, one_off) for chart in charts]
        blocks += simulations

        findings = []
        if not fits:
            findings.append(
                "Die Tabelle zeigt alle Produkte; für die Diagramme habe ich je Anbieter eines "
                "gewählt."
            )
        checkable = [offer for offer in offers if offer.simulates]
        unchecked = [offer.name for offer in offers if not offer.simulates]
        among = "unter den Anbietern mit Simulation " if unchecked else ""
        for simulation in simulations:
            if len(simulation.entries) > 1 and simulation.same_product():
                findings.append(
                    f"Beim gleichen Produkt unterscheiden sich nur die Kosten der Anbieter: "
                    f"{simulation.best().provider} ist {among}am günstigsten."
                )
        if any(not simulation.same_product() for simulation in simulations):
            findings.append(
                "Verschiedene Produkte lassen sich nur bei den Kosten sicher vergleichen: Die "
                "Kosten stehen fest, die frühere Wertentwicklung ist keine Prognose."
            )
        if unchecked:
            verb = "nennt" if len(unchecked) == 1 else "nennen"
            offer_it = "bietet" if len(unchecked) == 1 else "bieten"
            findings.append(
                f"{' und '.join(unchecked)} {verb} Konditionen, {offer_it} aber keine Simulation "
                "an; die Produkte dort lassen sich nach Anlageschwerpunkt, Risikoindikator und "
                "Kosten vergleichen."
            )
        # A proposal needs evidence: among several providers, the one whose figures can be checked.
        proposed = checkable[0] if unchecked and len(checkable) == 1 else None
        if proposed:
            findings.append(
                f"Ich schlage {proposed.name} vor: Nur dort kann ich mit vom Anbieter signierten "
                "Zahlen nachrechnen, was aus den Einzahlungen nach Kosten geworden wäre. Die "
                "Entscheidung liegt bei Ihnen."
            )
        findings.append(
            "Bei welchem Anbieter soll ich ein Depot eröffnen?"
            if len(offers) > 1
            else f"Soll ich bei {offers[0].name} ein Depot eröffnen?"
        )
        blocks.append(TextBlock(text=" ".join(findings)))
        return Reply(
            blocks=blocks,
            suggestions=[
                *(
                    f"Eröffne ein Depot bei {offer.name}"
                    for offer in sorted(offers, key=lambda offer: offer is not proposed)
                ),
                *([] if fits else _closer_looks(choice)),
            ],
            proposed=proposed.name if proposed else None,
        )

    async def _simulate(
        self, chart: list[Line], monthly: Decimal | None, one_off: Decimal | None
    ) -> SimulationBlock:
        """Ask each provider what the same payments into its product would have become."""
        amounts = {
            name: str(amount)
            for name, amount in (("monthly", monthly), ("one_off", one_off))
            if amount
        }
        entries, notices = [], []
        for line, (label, colour, style) in zip(chart, _keys(chart), strict=True):
            report = await comparison.simulate(
                line.offer, [{"isin": line.product["isin"], **amounts}], YEARS
            )
            notices = report["notices"]
            entries.append(
                SimulationEntry(
                    provider=line.offer.name,
                    product=line.product["name"],
                    label=label,
                    colour=colour,
                    style=style,
                    simulation=report["simulation"],
                )
            )
        return SimulationBlock(
            title=f"{_plan(monthly, one_off)}: {_subject(chart)}", entries=entries, notices=notices
        )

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

    async def order(
        self, side: str, amount: Decimal | None, request: str, provider: str = ""
    ) -> Reply:
        """Place an order for the product the request names, in the depot opened in this chat.

        The agent does not choose for the customer: without an amount or without exactly one
        product named, it asks instead of ordering.
        """
        if self.chosen is None or self.case is None or self.case["status"] != "opened":
            return Reply(blocks=[TextBlock(text="Dafür brauchen Sie zuerst ein eröffnetes Depot.")])
        if provider and not comparison.named([self.chosen], [provider]):
            return Reply(
                blocks=[
                    TextBlock(
                        text=f"In diesem Chat führe ich Ihr Depot bei {self.chosen.name}. Bei "
                        "einem anderen Anbieter müsste ich zuerst ein Depot eröffnen."
                    )
                ],
                suggestions=self._order_ideas(),
            )
        if amount is None:
            return Reply(
                blocks=[TextBlock(text="Für welchen Betrag in Euro?")],
                suggestions=self._order_ideas(),
            )
        named = [
            p for p in self.chosen.products if p["name"].lower() in request.lower()
        ] or comparison.matching(self.chosen, "all", [request])
        if len(named) != 1:
            return Reply(
                blocks=[TextBlock(text="Welches Produkt genau? " + _catalogue([self.chosen]))],
                suggestions=self._order_ideas(),
            )
        (product,) = named
        if await self._mandate() is None:
            return self._ask_for_mandate(request)

        async with self._transactions() as gateway:
            order = await call(
                gateway,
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
        """Sentences for an order, to be completed by the customer.

        The agent names neither a product nor an amount here: which product to buy and for how
        much is the customer's decision. Only the provider is known, from the opened depot.
        """
        assert self.chosen is not None
        return [
            f"Kaufe für {GAP} € das Produkt {GAP} bei {self.chosen.name}",
            f"Verkaufe für {GAP} € das Produkt {GAP} bei {self.chosen.name}",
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


def _answer(blocks: list[Block], text: str) -> Reply:
    return Reply(blocks=[*blocks, TextBlock(text=text)])


def _catalogue(offers: list[Offer]) -> str:
    """What the providers have, so that the next question can name a product that exists."""
    return " ".join(
        f"{offer.name} führt: {', '.join(product['name'] for product in offer.products)}."
        for offer in offers
    )


def _missing(focus: Focus, products: Sequence[str]) -> str:
    if products:
        return "kein passendes Produkt im Angebot"
    return (
        "keine Indexfonds im Angebot"
        if focus == "index_funds"
        else "keine gemanagten Fonds im Angebot"
    )


def _group(product: comparison.Product) -> str:
    """Index funds are comparable if they track the same index; other funds within their class."""
    product_class: str = product["product_class"]
    return str(product.get("tracked_index") or CLASS_NAMES.get(product_class, product_class))


def _rows(choice: Choice, exclusive: set[str]) -> list[ComparisonRow]:
    """The chosen products of each provider, with comparable products in the same row."""
    groups = list(dict.fromkeys(_group(product) for _, products in choice for product in products))
    order = [*CLASS_NAMES.values()]
    groups.sort(key=lambda group: (group in order, order.index(group) if group in order else group))
    return [
        ComparisonRow(
            label=group,
            cells=[
                [
                    ProductCell.model_validate(
                        product | {"exclusive": product["isin"] in exclusive}
                    )
                    for product in products
                    if _group(product) == group
                ]
                for _, products in choice
            ],
        )
        for group in groups
    ]


def _keys(chart: list[Line]) -> list[tuple[str, str, Literal["solid", "dashed", "dotted"]]]:
    """Label, colour and line style of each line: colour shows what differs between the lines.

    If every provider has one line, the lines are told apart by the providers' own colours. If
    a provider has several, each product gets a colour of its own; the same product in another
    depot keeps its colour, and the line style tells the depots apart.
    """
    providers = list(dict.fromkeys(line.offer.name for line in chart))
    products = list(dict.fromkeys(line.product["isin"] for line in chart))
    keys = []
    for line in chart:
        if len(providers) == 1:
            label = line.product["name"]
        elif len(products) == 1:
            label = line.offer.name
        else:
            label = f"{line.product['name']} · {line.offer.name}"
        if len(chart) == len(providers):
            keys.append((label, line.offer.provider.profile.colour, STYLES[0]))
        else:
            colour = PALETTE[products.index(line.product["isin"])]
            keys.append((label, colour, STYLES[providers.index(line.offer.name) % len(STYLES)]))
    return keys


def _plan(monthly: Decimal | None, one_off: Decimal | None) -> str:
    parts = [
        *([f"Einmalanlage {_amount(one_off)}"] if one_off else []),
        *([f"Sparplan {_amount(monthly)} monatlich"] if monthly else []),
    ]
    return f"{' und '.join(parts)}, {YEARS} Jahre"


def _amount(amount: Decimal) -> str:
    """An amount without cents where it has none: 5.000 €."""
    return euro(amount).replace(",00", "")


def _subject(chart: list[Line]) -> str:
    providers = {line.offer.name for line in chart}
    products = {line.product["name"] for line in chart}
    if len(providers) == 1:
        (provider,) = providers
        return (
            f"{next(iter(products))} bei {provider}"
            if len(chart) == 1
            else f"Produkte bei {provider}"
        )
    if len(products) == 1:
        return f"{next(iter(products))} im Depotvergleich"
    return "Produkte im Vergleich"


def _closer_looks(choice: Choice) -> list[str]:
    """Narrower questions after a broad one: inside one depot, and one index across depots."""
    ideas = []
    with_funds = [
        o
        for o, products in choice
        if o.simulates and any(p["product_class"] != "index_fund" for p in products)
    ]
    if with_funds:
        ideas.append(f"Vergleiche alle gemanagten Fonds von {with_funds[-1].name}")
    if any(
        product.get("tracked_index") == MAIN_INDEX for _, products in choice for product in products
    ):
        ideas.append(f"Vergleiche die ETFs auf den {MAIN_INDEX} bei {choice[0][0].name}")
    return ideas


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
