from decimal import Decimal
from typing import Any

import pytest

from artefacts.keys import generate_private_key
from customer_agent import comparison
from customer_agent.assistant import (
    Assistant,
    CaseBlock,
    ComparisonBlock,
    Intent,
    PortraitBlock,
    Reply,
    SimulationBlock,
    SimulationEntry,
    TextBlock,
    interpret,
)
from customer_agent.comparison import Offer
from customer_agent.text import render
from tests.customer_agent.test_comparison import a_product, a_provider


@pytest.mark.parametrize(
    ("sentence", "intent"),
    [
        ("Vergleiche Depots für einen Sparplan", Intent("compare")),
        (
            "Welche Anbieter haben gemanagte Fonds im Angebot?",
            Intent("compare", focus="managed_funds"),
        ),
        ("Welche Anbieter haben eigene Fonds?", Intent("compare", focus="managed_funds")),
        (
            "Wo ist ein ETF auf den MSCI World am günstigsten? Vergleiche.",
            Intent("compare", focus="index_funds"),
        ),
        ("Eröffne ein Depot bei Blau Invest", Intent("open")),
        ("Kaufe für 200 € den Indexa MSCI World UCITS ETF", Intent("buy", Decimal("200"))),
        ("Verkaufe für 99,50 € den BlauGlobal", Intent("sell", Decimal("99.50"))),
        ("Wie ist der Status?", Intent("status")),
        ("Guten Morgen", Intent("unknown")),
    ],
)
def test_sentences_are_mapped_to_actions(sentence: str, intent: Intent) -> None:
    assert interpret(sentence) == intent


def an_entry(provider: str, result: str) -> SimulationEntry:
    return SimulationEntry(
        provider=provider,
        product="P",
        label=provider,
        colour="#000",
        simulation={"summary": {"result": result}},
    )


def test_the_best_line_has_the_highest_result_after_costs() -> None:
    block = SimulationBlock(
        title="Sparplan",
        entries=[an_entry("Blau", "11660.60"), an_entry("Rot", "11536.10")],
        notices=[],
    )
    assert block.best().provider == "Blau"


def test_blocks_are_rendered_as_german_text() -> None:
    block = CaseBlock(
        provider="Blau Invest", colour="#1f4e9c", status="opened", notes=[], depot_number="0001"
    )
    assert render(block).startswith("[Anbieter] Blau Invest: Status opened. Depot 0001.")


# --- a comparison shows only what was asked for ---------------------------------------------


def an_offer(name: str, *products: dict[str, object], simulates: bool = True) -> Offer:
    about = {
        "summary": f"{name} über sich.",
        "founded": 1956,
        "customers_million": "5.2",
        "assets_billion_eur": "480",
        "client_groups": "Privatanleger",
        "partner_banks": None,
    }
    depot = {"id": "depot", "opening_fee": "0.00", "yearly_fee": "12.00"}
    return Offer(a_provider(name), {"about": about}, depot, list(products), simulates)


WORLD = a_product("WORLD", "0.20")
OTHER_WORLD = a_product("OTHER WORLD", "0.12")
EQUITY_FUND = a_product("EQUITY", "1.45", "5.00", index=None)
RED_FUND = a_product("RED", "1.48", "3.75", index=None)
RED_GERMANY = a_product("RED GERMANY", "1.42", "5.26", index=None)


@pytest.fixture
def agent(monkeypatch: pytest.MonkeyPatch) -> Assistant:
    """An agent that already knows three verified providers; simulations are stubbed."""

    async def simulated(
        offer: Offer, positions: list[dict[str, str]], years: int
    ) -> dict[str, Any]:
        return {"simulation": {"summary": {"result": "100.00"}}, "notices": ["Hinweis"]}

    monkeypatch.setattr(comparison, "simulate", simulated)
    agent = Assistant("anna", "http://unused", generate_private_key())
    agent.offers = [
        an_offer("Blau Invest", WORLD, OTHER_WORLD, EQUITY_FUND),
        an_offer("Rot Invest", WORLD, RED_FUND, RED_GERMANY),
        an_offer("Grau Broker", WORLD, OTHER_WORLD),
    ]
    return agent


def only[T](kind: type[T], reply: Reply) -> list[T]:
    return [block for block in reply.blocks if isinstance(block, kind)]


def columns(table: ComparisonBlock) -> list[str]:
    return [provider.name for provider in table.providers]


def offered(table: ComparisonBlock) -> set[str]:
    return {cell.name for row in table.rows for cells in row.cells for cell in cells}


def drawn(simulation: SimulationBlock) -> list[tuple[str, str]]:
    return [(entry.provider, entry.product) for entry in simulation.entries]


async def test_a_question_about_managed_funds_leaves_out_index_products_and_brokers(
    agent: Assistant,
) -> None:
    reply = await agent.compare("managed_funds")

    (table,) = only(ComparisonBlock, reply)
    assert columns(table) == ["Blau Invest", "Rot Invest"]
    assert [(entry.name, entry.reason) for entry in table.left_out] == [
        ("Grau Broker", "keine gemanagten Fonds im Angebot")
    ]
    assert offered(table) == {"EQUITY", "RED", "RED GERMANY"}  # no index product anywhere

    (simulation,) = only(SimulationBlock, reply)
    assert drawn(simulation) == [
        ("Blau Invest", "EQUITY"),
        ("Rot Invest", "RED"),
        ("Rot Invest", "RED GERMANY"),
    ]
    assert reply.suggestions == [
        "Eröffne ein Depot bei Blau Invest",
        "Eröffne ein Depot bei Rot Invest",
    ]


async def test_a_question_about_one_provider_shows_that_provider_only(agent: Assistant) -> None:
    reply = await agent.handle("Vergleiche alle gemanagte Fonds vom Rot Invest")

    (table,) = only(ComparisonBlock, reply)
    assert table.title == "Konditionen bei Rot Invest"
    assert columns(table) == ["Rot Invest"]
    assert table.left_out == []
    assert offered(table) == {"RED", "RED GERMANY"}
    (portraits,) = only(PortraitBlock, reply)
    assert [portrait.name for portrait in portraits.providers] == ["Rot Invest"]

    # Several products in one depot: named by product, each in a colour of its own.
    (simulation,) = only(SimulationBlock, reply)
    assert [entry.label for entry in simulation.entries] == ["RED", "RED GERMANY"]
    assert len({entry.colour for entry in simulation.entries}) == 2
    assert reply.suggestions == ["Eröffne ein Depot bei Rot Invest"]


async def test_one_product_is_compared_across_depots_in_the_providers_colours(
    agent: Assistant,
) -> None:
    reply = await agent.compare(products=["WORLD"])

    (simulation,) = only(SimulationBlock, reply)
    assert drawn(simulation) == [
        ("Blau Invest", "WORLD"),
        ("Rot Invest", "WORLD"),
        ("Grau Broker", "WORLD"),
    ]
    assert [entry.label for entry in simulation.entries] == [
        "Blau Invest",
        "Rot Invest",
        "Grau Broker",
    ]
    assert simulation.title == "Sparplan 100 € monatlich, 10 Jahre: WORLD im Depotvergleich"


async def test_products_of_one_index_are_compared_inside_one_depot(agent: Assistant) -> None:
    reply = await agent.compare("index_funds", ["Blau"], ["MSCI World"], one_off=Decimal(5000))

    (table,) = only(ComparisonBlock, reply)
    assert columns(table) == ["Blau Invest"]
    assert [row.label for row in table.rows] == ["MSCI World"]
    (simulation,) = only(SimulationBlock, reply)
    assert drawn(simulation) == [("Blau Invest", "WORLD"), ("Blau Invest", "OTHER WORLD")]
    assert simulation.title == "Einmalanlage 5.000 €, 10 Jahre: Produkte bei Blau Invest"


async def test_the_same_product_keeps_its_colour_and_the_line_style_tells_depots_apart(
    agent: Assistant,
) -> None:
    reply = await agent.compare("index_funds", ["Blau", "Grau"])

    (simulation,) = only(SimulationBlock, reply)
    by_line = {
        (entry.provider, entry.product): (entry.colour, entry.style) for entry in simulation.entries
    }
    assert by_line[("Blau Invest", "WORLD")][0] == by_line[("Grau Broker", "WORLD")][0]
    assert by_line[("Blau Invest", "WORLD")][0] != by_line[("Blau Invest", "OTHER WORLD")][0]
    assert by_line[("Blau Invest", "WORLD")][1] == "solid"
    assert by_line[("Grau Broker", "WORLD")][1] == "dashed"
    assert simulation.entries[0].label == "WORLD · Blau Invest"


async def test_a_broad_question_draws_one_line_per_provider_and_lists_everything(
    agent: Assistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(comparison, "MAX_LINES", 4)
    reply = await agent.compare()

    (table,) = only(ComparisonBlock, reply)
    assert offered(table) == {"WORLD", "OTHER WORLD", "EQUITY", "RED", "RED GERMANY"}
    exclusive = {c.name for row in table.rows for cells in row.cells for c in cells if c.exclusive}
    assert exclusive == {"EQUITY", "RED", "RED GERMANY"}

    same_index_product, managed_funds = only(SimulationBlock, reply)
    assert {entry.product for entry in same_index_product.entries} == {"WORLD"}
    assert drawn(managed_funds) == [("Blau Invest", "EQUITY"), ("Rot Invest", "RED")]
    assert reply.suggestions[3:] == [
        "Vergleiche alle gemanagten Fonds von Rot Invest",
        "Vergleiche die ETFs auf den MSCI World bei Blau Invest",
    ]


async def test_different_products_in_different_depots_are_compared(agent: Assistant) -> None:
    # Products given where providers are expected: still what the customer asked about.
    reply = await agent.compare(providers=["EQUITY", "RED"])

    (table,) = only(ComparisonBlock, reply)
    assert columns(table) == ["Blau Invest", "Rot Invest"]
    (simulation,) = only(SimulationBlock, reply)
    assert [entry.label for entry in simulation.entries] == [
        "EQUITY · Blau Invest",
        "RED · Rot Invest",
    ]
    assert [entry.style for entry in simulation.entries] == ["solid", "solid"]


async def test_an_unknown_provider_or_product_is_answered_in_words(agent: Assistant) -> None:
    for unknown in (
        await agent.compare(providers=["Gelb Invest"]),
        await agent.compare(providers=["Rot"], products=["DAX"]),
    ):
        (text,) = unknown.blocks
        assert isinstance(text, TextBlock)
        assert "Rot Invest führt: WORLD, RED, RED GERMANY." in text.text

    # A product that exists, but not at the provider asked about.
    elsewhere = await agent.compare(providers=["Grau"], products=["EQUITY"])
    assert only(ComparisonBlock, elsewhere) == []


async def test_a_provider_is_introduced_once_in_its_own_words(agent: Assistant) -> None:
    first = await agent.compare("managed_funds")
    (portraits,) = only(PortraitBlock, first)
    assert [p.summary for p in portraits.providers] == [
        "Blau Invest über sich.",
        "Rot Invest über sich.",
    ]
    assert ("Kunden", "5,2 Mio.") in [(f.label, f.value) for f in portraits.providers[0].facts]

    second = await agent.compare("all")
    (later,) = only(PortraitBlock, second)
    assert [p.name for p in later.providers] == ["Grau Broker"]  # the others are known already


# --- a proposal needs figures the agent can check -------------------------------------------


@pytest.fixture
def one_without_simulation(agent: Assistant) -> Assistant:
    """The same providers, but Rot Invest publishes its conditions only."""
    agent.offers = [
        an_offer("Rot Invest", WORLD, RED_FUND, RED_GERMANY, simulates=False),
        an_offer("Blau Invest", WORLD, OTHER_WORLD, EQUITY_FUND),
        an_offer("Grau Broker", WORLD, OTHER_WORLD),
    ]
    return agent


def last_text(reply: Reply) -> str:
    return only(TextBlock, reply)[-1].text


async def test_the_agent_proposes_the_only_provider_whose_figures_it_can_check(
    one_without_simulation: Assistant,
) -> None:
    reply = await one_without_simulation.compare("managed_funds")

    (table,) = only(ComparisonBlock, reply)
    assert columns(table) == ["Rot Invest", "Blau Invest"]  # conditions of both are shown
    (simulation,) = only(SimulationBlock, reply)
    assert drawn(simulation) == [("Blau Invest", "EQUITY")]  # a chart only where one is offered
    assert reply.proposed == "Blau Invest"
    assert "Rot Invest nennt Konditionen, bietet aber keine Simulation an" in last_text(reply)
    assert "Ich schlage Blau Invest vor" in last_text(reply)
    assert reply.suggestions == [
        "Eröffne ein Depot bei Blau Invest",
        "Eröffne ein Depot bei Rot Invest",
    ]


async def test_without_a_difference_in_what_can_be_checked_nobody_is_proposed(
    one_without_simulation: Assistant,
) -> None:
    # Several providers can be checked: the cheapest is named among those, nobody is proposed.
    several = await one_without_simulation.compare(products=["WORLD"])
    (simulation,) = only(SimulationBlock, several)
    assert drawn(simulation) == [("Blau Invest", "WORLD"), ("Grau Broker", "WORLD")]
    assert "unter den Anbietern mit Simulation am günstigsten" in last_text(several)
    assert several.proposed is None

    # A provider asked about alone is shown without a chart and without a proposal.
    alone = await one_without_simulation.compare(providers=["Rot"])
    assert only(SimulationBlock, alone) == []
    assert "bietet aber keine Simulation an" in last_text(alone)
    assert alone.proposed is None


async def test_a_provider_without_simulation_is_still_described_by_its_products(
    agent: Assistant,
) -> None:
    described = RED_FUND | {"description": "Investiert weltweit.", "risk_indicator": 4}
    agent.offers = [an_offer("Rot Invest", described, simulates=False)]

    reply = await agent.compare("managed_funds")

    (table,) = only(ComparisonBlock, reply)
    (cell,) = table.rows[0].cells[0]
    assert (cell.description, cell.risk_indicator) == ("Investiert weltweit.", 4)
    assert "Risikoindikator 4 von 7" in render(table)
    assert "RED (" in render(table) and "): Investiert weltweit." in render(table)
    assert "nach Anlageschwerpunkt, Risikoindikator und Kosten" in last_text(reply)


async def test_if_every_provider_can_be_checked_nobody_is_proposed(agent: Assistant) -> None:
    reply = await agent.compare("managed_funds")
    assert reply.proposed is None
    assert "Simulation" not in last_text(reply)


# --- an order is the customer's decision ----------------------------------------------------


@pytest.fixture
def with_depot(agent: Assistant) -> Assistant:
    agent.chosen = agent.offers[0]
    agent.case = {"status": "opened"}
    return agent


def said(reply: Reply) -> str:
    (text,) = reply.blocks
    assert isinstance(text, TextBlock)
    return text.text


async def test_suggested_orders_leave_product_and_amount_to_the_customer(
    with_depot: Assistant,
) -> None:
    reply = await with_depot.handle("Kaufe etwas")
    assert said(reply) == "Für welchen Betrag in Euro?"
    assert reply.suggestions == [
        "Kaufe für … € das Produkt … bei Blau Invest",
        "Verkaufe für … € das Produkt … bei Blau Invest",
    ]


async def test_the_agent_asks_for_the_product_instead_of_choosing_one(
    with_depot: Assistant,
) -> None:
    unnamed = await with_depot.handle("Kaufe für 200 € das Produkt … bei Blau Invest")
    assert said(unnamed).startswith("Welches Produkt genau? Blau Invest führt: WORLD, ")

    ambiguous = await with_depot.order("buy", Decimal(200), "MSCI")
    assert said(ambiguous).startswith("Welches Produkt genau?")


async def test_an_order_goes_to_the_provider_of_the_opened_depot_only(
    with_depot: Assistant,
) -> None:
    reply = await with_depot.handle("Kaufe für 200 € das Produkt EQUITY bei Rot Invest")
    assert "Depot bei Blau Invest" in said(reply)
