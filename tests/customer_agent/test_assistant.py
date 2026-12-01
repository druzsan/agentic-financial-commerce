from decimal import Decimal

import pytest

from customer_agent.assistant import (
    CaseBlock,
    Intent,
    SimulationBlock,
    SimulationEntry,
    interpret,
)
from customer_agent.text import render


@pytest.mark.parametrize(
    ("sentence", "intent"),
    [
        ("Vergleiche Depots für einen Sparplan", Intent("compare")),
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
