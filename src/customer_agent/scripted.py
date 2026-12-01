"""A scripted run without a language model: the same steps an agent would take, in fixed order.

Used to show and to check the whole chain deterministically. The steps a person would do in
the wallet (issue a mandate, approve a request) are done here through the wallet's interface
and are marked as such in the output.

Run with:  python -m customer_agent.scripted [customer] [provider]

Without a provider the agent proposes the one with the best simulated result.
"""

import asyncio
import os
import sys
from decimal import Decimal
from typing import Any

import httpx2

from artefacts.keys import generate_private_key, public_key_to_text
from customer_agent import comparison
from customer_agent.comparison import Offer
from customer_agent.provider_client import MandateAuth, ToolRefused, call, connect
from customer_agent.trust import NotTrusted, listings, verify

MOCKS_URL = os.environ.get("MOCKS_URL", "http://localhost:8100")
INDEX = "MSCI World"
YEARS = 10


def say(actor: str, text: str) -> None:
    print(f"[{actor:^8}] {text}", flush=True)


def show(title: str, text: str) -> None:
    print(f"\n{title}\n{text}\n", flush=True)


async def as_customer(http: httpx2.AsyncClient, method: str, path: str, **kwargs: Any) -> Any:
    response = await http.request(method, f"/wallet{path}", **kwargs)
    response.raise_for_status()
    return response.json()


async def find_providers() -> list[Offer]:
    """Scenario 1, first half: find providers, keep only the verified ones."""
    offers = []
    for listing in await listings(MOCKS_URL):
        try:
            provider = await verify(listing, MOCKS_URL)
        except NotTrusted as reason:
            say("Agent", f"Verworfen: „{listing.name}“ ({listing.endpoint}): {reason}.")
            continue
        profile = provider.profile
        say("Agent", f"Geprüft: {profile.name}, Register {profile.register_number}.")
        offers.append(await comparison.collect(provider))
    return offers


async def simulate_each(
    offers: list[Offer], products: list[dict[str, Any] | None], amount: dict[str, str]
) -> list[dict[str, Any] | None]:
    """Run one position at every provider that offers the product chosen for it."""
    reports: list[dict[str, Any] | None] = []
    for offer, product in zip(offers, products, strict=True):
        positions = [{"isin": product["isin"], **amount}] if product else []
        reports.append(await comparison.simulate(offer, positions, YEARS) if product else None)
    return reports


def names_of(products: list[dict[str, Any] | None]) -> list[str | None]:
    return [product["name"] if product else None for product in products]


async def compare(offers: list[Offer]) -> Offer:
    """Scenario 1, second half: compare offers and simulations; return the proposal."""
    names = [offer.name for offer in offers]
    show("Vergleich der Depots", comparison.offers_table(offers))
    print(comparison.unique_lines(offers), flush=True)

    # The same product everywhere: the difference in the result is the difference in costs.
    shared = comparison.common_product(offers, INDEX)
    assert shared is not None
    same_product = [offer.by_isin(shared["isin"]) for offer in offers]
    savings_plans = await simulate_each(offers, same_product, {"monthly": "100"})
    show(
        f"Sparplan 100 € monatlich, {YEARS} Jahre (historisch), gleiches Produkt bei allen",
        comparison.simulations_table(names, names_of(same_product), savings_plans),
    )

    # Managed funds exist only at their own provider: here the products differ, not only costs.
    funds = [offer.of_class("managed_equity_fund") for offer in offers]
    managed = await simulate_each(offers, funds, {"one_off": "5000"})
    show(
        f"Einmalanlage 5.000 € in einen gemanagten Aktienfonds, {YEARS} Jahre (historisch)",
        comparison.simulations_table(names, names_of(funds), managed),
    )
    for notice in next(report for report in savings_plans if report)["notices"]:
        say("Hinweis", notice)

    results = [
        (Decimal(report["simulation"]["summary"]["result"]), position)
        for position, report in enumerate(savings_plans)
        if report
    ]
    return offers[max(results)[1]]


async def open_and_buy(customer: str, offer: Offer, wallet: httpx2.AsyncClient) -> None:
    """Scenarios 2 to 4: act under a mandate at the chosen provider."""
    profile = offer.provider.profile
    product = offer.cheapest(INDEX)
    assert product is not None

    agent_key = generate_private_key()
    issued = await as_customer(
        wallet,
        "POST",
        f"/customers/{customer}/mandates",
        json={
            "agent_key": public_key_to_text(agent_key.public_key()),
            "operations": ["open_depot", "buy"],
            "product_classes": ["index_fund"],
            "max_per_order": "500",
            "max_total": "1000",
        },
    )
    mandate = issued["mandate"]
    say(
        "Kunde",
        "Mandat erteilt: Depot eröffnen und kaufen, Indexfonds, höchstens "
        f"{mandate['max_per_order']} € je Auftrag, {mandate['max_total']} € gesamt.",
    )

    auth = MandateAuth(
        mandate_token=issued["token"],
        mandate_id=mandate["id"],
        provider_id=profile.provider_id,
        agent_key=agent_key,
    )
    async with connect(profile.transaction_endpoint, auth) as provider:
        case = await call(provider, "start_depot_opening", depot_model=offer.depot["id"])
        say(
            "Agent", f"Fall gestartet bei {profile.name}, nächster Schritt: {case['next_actions']}."
        )

        try:
            await call(provider, "open_depot", case_id=case["case_id"])
        except ToolRefused as refusal:
            say("Anbieter", f"Übersprungener Schritt abgelehnt: {refusal}")

        case = await call(provider, "identify_customer", case_id=case["case_id"])
        say("Anbieter", f"Status nach Prüfung: {case['status']}. {' '.join(case['notes'])}")
        if case["status"] != "cleared":
            say("Agent", "Ohne Eingriff eines Menschen geht es hier nicht weiter.")
            return

        case = await call(provider, "open_depot", case_id=case["case_id"])
        say("Anbieter", f"Depot {case['depot_number']} eröffnet.")

        for amount in ("200", "900"):
            order = await call(
                provider,
                "place_order",
                case_id=case["case_id"],
                isin=product["isin"],
                side="buy",
                amount=amount,
            )
            say(
                "Anbieter", f"Kauf über {amount} €: {order['status']}. {' '.join(order['reasons'])}"
            )

        # --- the provider asked the customer directly; the customer decides in the wallet ---
        requests = await as_customer(wallet, "GET", f"/customers/{customer}/confirmation-requests")
        for pending in (r for r in requests if r["status"] == "pending"):
            say("Wallet", f"Freigabeanfrage von {pending['provider_name']}: {pending['summary']}")
            await as_customer(wallet, "POST", f"/confirmation-requests/{pending['id']}/approval")
            say("Kunde", "In der Wallet freigegeben.")
            order = await call(provider, "get_order", order_id=pending["subject_id"])
            say("Anbieter", f"{pending['summary']}: {order['status']}.")

    for note in await as_customer(wallet, "GET", f"/customers/{customer}/notifications"):
        say("Wallet", f"{note['provider_name']}: {note['message']}")


async def main(customer: str, wanted: str | None) -> None:
    offers = await find_providers()
    proposal = await compare(offers)
    say("Agent", f"Vorschlag für den Sparplan: {proposal.name} (geringste Kosten).")

    chosen = next((o for o in offers if wanted and wanted.lower() in o.name.lower()), proposal)
    agreed = chosen is proposal
    say("Kunde", f"Einverstanden mit {chosen.name}." if agreed else f"Ich wähle {chosen.name}.")
    async with httpx2.AsyncClient(base_url=MOCKS_URL, timeout=30) as wallet:
        await open_and_buy(customer, chosen, wallet)


if __name__ == "__main__":
    arguments = sys.argv[1:]
    asyncio.run(
        main(
            arguments[0] if arguments else "anna",
            arguments[1] if len(arguments) > 1 else None,
        )
    )
