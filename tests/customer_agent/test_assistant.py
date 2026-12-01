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


def an_entry(provider: str, result: str | None) -> SimulationEntry:
    simulation = {"summary": {"result": result}} if result else None
    return SimulationEntry(provider=provider, colour="#000", product="P", simulation=simulation)


def test_the_best_provider_has_the_highest_result_after_costs() -> None:
    block = SimulationBlock(
        title="Sparplan",
        entries=[an_entry("Blau", "11660.60"), an_entry("Rot", "11536.10"), an_entry("Grau", None)],
        notices=[],
    )
    assert block.best_provider() == "Blau"


def test_blocks_are_rendered_as_german_text() -> None:
    block = CaseBlock(
        provider="Blau Invest", colour="#1f4e9c", status="opened", notes=[], depot_number="0001"
    )
    assert render(block).startswith("[Anbieter] Blau Invest: Status opened. Depot 0001.")


# --- a comparison shows only what was asked for ---------------------------------------------


def an_offer(name: str, *products: dict[str, object]) -> Offer:
    about = {
        "summary": f"{name} über sich.",
        "founded": 1956,
        "customers_million": "5.2",
        "assets_billion_eur": "480",
        "client_groups": "Privatanleger",
        "partner_banks": None,
    }
    depot = {"id": "depot", "opening_fee": "0.00", "yearly_fee": "12.00"}
    return Offer(a_provider(name), {"about": about}, depot, list(products))


WORLD = a_product("WORLD", "0.20")
EQUITY_FUND = a_product("EQUITY", "1.45", "5.00", index=None)
OTHER_FUND = a_product("OTHER", "1.48", "3.75", index=None)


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
        an_offer("Blau Invest", WORLD, EQUITY_FUND),
        an_offer("Rot Invest", WORLD, OTHER_FUND),
        an_offer("Grau Broker", WORLD),
    ]
    return agent


def only[T](kind: type[T], reply: Reply) -> list[T]:
    return [block for block in reply.blocks if isinstance(block, kind)]


async def test_a_question_about_managed_funds_leaves_out_index_products_and_brokers(
    agent: Assistant,
) -> None:
    reply = await agent.compare("managed_funds")

    (table,) = only(ComparisonBlock, reply)
    assert [provider.name for provider in table.providers] == ["Blau Invest", "Rot Invest"]
    assert [(entry.name, entry.reason) for entry in table.left_out] == [
        ("Grau Broker", "keine gemanagten Fonds im Angebot")
    ]
    offered = {cell.name for row in table.rows for cells in row.cells for cell in cells}
    assert offered == {"EQUITY", "OTHER"}  # no index product anywhere

    (simulation,) = only(SimulationBlock, reply)
    assert [entry.product for entry in simulation.entries] == ["EQUITY", "OTHER"]
    assert reply.suggestions == [
        "Eröffne ein Depot bei Blau Invest",
        "Eröffne ein Depot bei Rot Invest",
    ]


async def test_a_question_about_index_funds_shows_no_managed_funds(agent: Assistant) -> None:
    reply = await agent.compare("index_funds")

    (table,) = only(ComparisonBlock, reply)
    assert len(table.providers) == 3
    assert table.left_out == []
    offered = {cell.name for row in table.rows for cells in row.cells for cell in cells}
    assert offered == {"WORLD"}
    (simulation,) = only(SimulationBlock, reply)
    assert {entry.product for entry in simulation.entries} == {"WORLD"}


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
