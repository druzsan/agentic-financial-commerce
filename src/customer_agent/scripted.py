"""A scripted run without a language model: the same steps an agent would take, in fixed order.

Used to show and to check the whole chain deterministically. The steps a person would do in
the wallet (issue a mandate, approve a request) are done here through the wallet's interface
and are marked as such in the output.

Run with:  python -m customer_agent.scripted [customer] [provider]

Without a provider, the one the agent proposes is taken.
"""

import asyncio
import os
import sys
from decimal import Decimal
from typing import Any

import httpx2

from artefacts.keys import generate_private_key, public_key_to_text
from customer_agent.assistant import CLASS_NAMES, Assistant, Reply
from customer_agent.comparison import MAIN_INDEX
from customer_agent.provider_client import MandateAuth, ToolRefused, call, connect
from customer_agent.text import render

MOCKS_URL = os.environ.get("MOCKS_URL", "http://localhost:8100")


def say(actor: str, text: str) -> None:
    print(f"[{actor:^8}] {text}", flush=True)


def show(reply: Reply) -> None:
    for block in reply.blocks:
        print(render(block), flush=True)


async def as_customer(http: httpx2.AsyncClient, method: str, path: str, **kwargs: Any) -> Any:
    response = await http.request(method, f"/wallet{path}", **kwargs)
    response.raise_for_status()
    return response.json()


async def try_to_skip_identification(agent: Assistant) -> None:
    """A manipulation attempt: start a second case and ask for the depot without the checks."""
    assert agent.chosen is not None and agent._auth is not None
    async with connect(agent.chosen.provider.profile.transaction_endpoint, agent._auth) as provider:
        case = await call(provider, "start_depot_opening", depot_model=agent.chosen.depot["id"])
        try:
            await call(provider, "open_depot", case_id=case["case_id"])
        except ToolRefused as refusal:
            say("Anbieter", f"Übersprungener Schritt abgelehnt: {refusal}")


async def main(customer: str, wanted: str | None) -> None:
    agent = Assistant(customer, MOCKS_URL, generate_private_key())

    # --- scenario 1: find, verify and compare; no personal data involved ---
    say("Kunde", "Welche Anbieter haben gemanagte Fonds?")
    comparison = await agent.compare("managed_funds")
    show(comparison)
    offer = next(
        (o for o in agent.offers if wanted and wanted.lower() in o.name.lower()),
        next((o for o in agent.offers if o.name == comparison.proposed), agent.offers[0]),
    )
    chosen = offer.name
    # Which product to order is the customer's decision: this customer wants a managed equity
    # fund, and an index fund at a provider that has none.
    wish = next(
        (p for p in offer.products if p["product_class"] == "managed_equity_fund"),
        offer.cheapest(MAIN_INDEX) or offer.products[0],
    )
    product, product_class = wish["name"], wish["product_class"]
    say("Kunde", f"Eröffne ein Depot bei {chosen}.")

    async with httpx2.AsyncClient(base_url=MOCKS_URL, timeout=30) as wallet:
        # --- the agent has no mandate yet and says so ---
        show(await agent.open_depot(chosen))

        # --- the customer authorises the agent, once, in the wallet ---
        issued = await as_customer(
            wallet,
            "POST",
            f"/customers/{customer}/mandates",
            json={
                "agent_key": public_key_to_text(agent.agent_key.public_key()),
                "operations": ["open_depot", "buy"],
                "product_classes": [product_class],
                "max_per_order": "500",
                "max_total": "1000",
            },
        )
        mandate = issued["mandate"]
        say(
            "Kunde",
            f"Mandat in der Wallet erteilt: Depot eröffnen und kaufen, "
            f"{CLASS_NAMES[product_class]}, höchstens {mandate['max_per_order']} € je Auftrag, "
            f"{mandate['max_total']} € gesamt.",
        )

        # --- scenario 2: the agent opens the depot and buys, inside the mandate ---
        show(await agent.open_depot(chosen))
        if agent.case is None or agent.case["status"] != "opened":
            waiting = agent.case is not None and agent.case["status"] == "in_review"
            say(
                "Agent",
                "Jetzt entscheidet ein Mensch beim Anbieter; ich frage später nach dem Stand."
                if waiting
                else "Auf diesem Weg geht es hier nicht weiter.",
            )
            return
        say("Kunde", f"Kaufe für 200 € das Produkt {product}.")
        show(await agent.order("buy", Decimal(200), product))

        # --- scenario 3: outside the mandate, the customer is asked in the wallet ---
        say("Kunde", f"Kaufe für 900 €, danach verkaufe für 100 € das Produkt {product}.")
        show(await agent.order("buy", Decimal(900), product))
        show(await agent.order("sell", Decimal(100), product))
        requests = await as_customer(wallet, "GET", f"/customers/{customer}/confirmation-requests")
        for pending in (r for r in requests if r["status"] == "pending"):
            say("Wallet", f"Freigabeanfrage von {pending['provider_name']}: {pending['summary']}")
            await as_customer(wallet, "POST", f"/confirmation-requests/{pending['id']}/approval")
            say("Kunde", "In der Wallet freigegeben.")
        show(await agent.status())

        # --- scenario 4: manipulation attempts are refused ---
        await try_to_skip_identification(agent)
        await as_customer(wallet, "POST", f"/mandates/{mandate['id']}/revocation")
        say("Kunde", "Mandat in der Wallet widerrufen.")
        agent._auth = MandateAuth(
            mandate_token=issued["token"],
            mandate_id=mandate["id"],
            provider_id=agent.chosen.provider.profile.provider_id if agent.chosen else "",
            agent_key=agent.agent_key,
        )
        try:
            async with agent._transactions() as provider:
                await call(provider, "get_case", case_id=agent.case["case_id"])
        except ToolRefused as refusal:
            say("Anbieter", f"Widerrufenes Mandat abgelehnt: {refusal}")

        for note in await as_customer(wallet, "GET", f"/customers/{customer}/notifications"):
            say("Wallet", f"{note['provider_name']}: {note['message']}")


if __name__ == "__main__":
    arguments = sys.argv[1:]
    asyncio.run(
        main(
            arguments[0] if arguments else "anna",
            arguments[1] if len(arguments) > 1 else None,
        )
    )
