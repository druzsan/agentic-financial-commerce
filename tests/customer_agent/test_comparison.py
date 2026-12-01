from datetime import UTC, datetime
from typing import Any

import pytest

from artefacts.attestation import issue_attestation
from artefacts.keys import generate_private_key, public_key_to_text
from artefacts.provider_profile import LicenceStatus, ProviderProfile, RegisterEntry
from customer_agent.comparison import Offer, common_product, euro, percent, unique_products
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
    assert common_product([BLAU, ROT, GRAU], "MSCI World")["isin"] == "A"  # type: ignore[index]
    assert common_product([BLAU, GRAU], "MSCI World")["isin"] == "B"  # type: ignore[index]
    assert common_product([BLAU, ROT, GRAU], "DAX") is None


def test_unique_products_are_offered_by_one_provider_only() -> None:
    unique = unique_products([BLAU, ROT, GRAU])
    assert {name: [p["isin"] for p in products] for name, products in unique.items()} == {
        "blau": ["F"],
        "rot": ["C"],
        "grau": [],
    }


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
