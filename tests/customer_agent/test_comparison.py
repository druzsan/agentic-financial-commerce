from datetime import UTC, datetime
from typing import Any

import pytest

from artefacts.attestation import issue_attestation
from artefacts.keys import generate_private_key, public_key_to_text
from artefacts.provider_profile import LicenceStatus, ProviderProfile, RegisterEntry
from customer_agent.comparison import (
    Offer,
    common_product,
    euro,
    exclusive,
    lines,
    matching,
    mentioned,
    named,
    percent,
    representatives,
)
from customer_agent.trust import NotTrusted, VerifiedProvider, accept

KEY = generate_private_key()


def a_provider(name: str) -> VerifiedProvider:
    domain = f"http://{name}"
    return VerifiedProvider(
        entry=RegisterEntry(
            provider_id=name,
            name=name,
            licence_scope=frozenset({"depot_business"}),
            status=LicenceStatus.ACTIVE,
            domain=domain,
            public_key=public_key_to_text(KEY.public_key()),
        ),
        profile=ProviderProfile(
            provider_id=name,
            name=name,
            colour="#000000",
            supervisor="BaFin",
            register_number="1",
            public_endpoint=f"{domain}/public/mcp",
            transaction_endpoint=f"{domain}/transactions/mcp",
        ),
    )


def a_product(isin: str, ter: str, buy_cost: str = "0", index: str | None = "MSCI World") -> Any:
    return {
        "isin": isin,
        "name": isin,
        "product_class": "index_fund" if index else "managed_equity_fund",
        "tracked_index": index,
        "ter": ter,
        "buy_cost": buy_cost,
        "sell_cost": "0",
    }


BLAU = Offer(
    a_provider("blau"),
    {},
    {},
    [
        a_product("A", "0.20", "0.50"),
        a_product("B", "0.12", "0.50"),
        a_product("F", "1.4", "5", None),
    ],
)
ROT = Offer(
    a_provider("rot"), {}, {}, [a_product("A", "0.20", "1.00"), a_product("C", "0.30", "1.00")]
)
GRAU = Offer(a_provider("grau"), {}, {}, [a_product("A", "0.20"), a_product("B", "0.12")])


def test_the_cheapest_product_counts_purchase_and_ongoing_costs() -> None:
    assert BLAU.cheapest("MSCI World")["isin"] == "B"  # type: ignore[index]
    assert ROT.cheapest("MSCI World")["isin"] == "A"  # type: ignore[index]
    assert BLAU.cheapest("DAX") is None


def test_a_common_product_is_one_every_provider_offers() -> None:
    assert common_product([BLAU.products, ROT.products, GRAU.products])["isin"] == "A"  # type: ignore[index]
    assert common_product([BLAU.products, GRAU.products])["isin"] == "B"  # type: ignore[index]
    assert common_product([[a_product("A", "0.2")], [a_product("C", "0.3")]]) is None


def test_exclusive_products_are_offered_by_one_provider_only() -> None:
    assert exclusive([BLAU, ROT, GRAU]) == {"F", "C"}


def isins(products: list[Any]) -> list[str]:
    return [product["isin"] for product in products]


def test_providers_are_chosen_by_name_or_a_part_of_it() -> None:
    everyone = [BLAU, ROT, GRAU]
    assert named(everyone, []) == everyone
    assert named(everyone, ["Rot"]) == [ROT]
    assert named(everyone, ["blau", "GRAU"]) == [BLAU, GRAU]
    assert named(everyone, ["Gelb"]) == []


def test_products_are_chosen_by_focus_and_terms() -> None:
    assert isins(matching(BLAU, "all", [])) == ["A", "B", "F"]
    assert isins(matching(BLAU, "index_funds", [])) == ["A", "B"]
    assert isins(matching(BLAU, "managed_funds", [])) == ["F"]
    assert isins(matching(GRAU, "managed_funds", [])) == []
    # An index selects every product tracking it; a full name selects that product alone.
    assert isins(matching(BLAU, "all", ["MSCI World"])) == ["A", "B"]
    assert isins(matching(BLAU, "all", ["b"])) == ["B"]
    assert isins(matching(BLAU, "all", ["B", "F"])) == ["B", "F"]
    assert isins(matching(BLAU, "all", ["DAX"])) == []


def test_a_product_is_found_by_the_words_of_its_name() -> None:
    world = a_product("X1", "0.2") | {"name": "Indexa MSCI World UCITS ETF"}
    other = a_product("X2", "0.1") | {"name": "Trackwell MSCI World UCITS ETF"}
    fund = a_product("X3", "1.4", index=None) | {"name": "Rot-Weltchampions"}
    offer = Offer(a_provider("rot"), {}, {}, [world, other, fund])

    assert isins(matching(offer, "all", ["Indexa MSCI World ETF"])) == ["X1"]
    assert isins(matching(offer, "all", ["ETFs"])) == ["X1", "X2"]
    assert isins(matching(offer, "all", ["Indexa", "Weltchampions"])) == ["X1", "X3"]
    assert isins(matching(offer, "all", ["gemanagte Fonds"])) == []


def test_a_sentence_names_providers_and_products() -> None:
    world = a_product("X1", "0.2") | {"name": "Indexa MSCI World UCITS ETF"}
    fund = a_product("X2", "1.4", index=None) | {"name": "Rot-Weltchampions"}
    offers = [
        Offer(a_provider("Blau Invest"), {}, {}, [world]),
        Offer(a_provider("Rot Invest"), {}, {}, [world, fund]),
    ]
    assert mentioned("Vergleiche alle gemanagte Fonds vom Rot Invest", offers) == (
        ["Rot Invest"],
        [],
    )
    assert mentioned("Vergleiche die ETFs auf den MSCI World bei Blau", offers) == (
        ["Blau Invest"],
        ["MSCI World"],
    )
    assert mentioned("Vergleiche den Indexa MSCI World UCITS ETF überall", offers) == (
        [],
        ["Indexa MSCI World UCITS ETF"],
    )
    assert mentioned("Vergleiche Depots", offers) == ([], [])


def test_a_large_choice_is_represented_by_one_line_per_provider() -> None:
    choice = [(offer, offer.products) for offer in (BLAU, ROT, GRAU)]
    assert len(lines(choice)) == 7

    index_funds, managed_funds = representatives(choice)
    # The same index product everywhere, each with the costs of its provider.
    assert [(line.offer.name, line.product["isin"]) for line in index_funds] == [
        ("blau", "A"),
        ("rot", "A"),
        ("grau", "A"),
    ]
    assert [line.product["buy_cost"] for line in index_funds] == ["0.50", "1.00", "0"]
    assert [(line.offer.name, line.product["isin"]) for line in managed_funds] == [("blau", "F")]


def test_amounts_are_written_the_german_way() -> None:
    assert euro("12000") == "12.000,00 €"
    assert euro("0.5") == "0,50 €"
    assert percent("0.12") == "0,12 %"


def test_a_report_is_accepted_only_with_the_providers_signature() -> None:
    provider = a_provider("blau")
    report: dict[str, Any] = {"provider_name": "blau", "end_value": "100.00"}
    attestation = issue_attestation(report, issuer_id="blau", issuer_key=KEY, now=datetime.now(UTC))

    assert accept(provider, report, attestation) == report
    with pytest.raises(NotTrusted):
        accept(provider, report | {"end_value": "999.00"}, attestation)
    with pytest.raises(NotTrusted):
        accept(a_provider("rot"), report, attestation)
