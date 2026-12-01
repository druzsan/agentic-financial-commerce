"""A scripted run without a language model: the same steps an agent would take, in fixed order.

Used to show and to check the whole chain deterministically. The steps a person would do in
the wallet (issue a mandate, approve a request) are done here through the wallet's interface
and are marked as such in the output.

Run with:  python -m customer_agent.scripted [customer]
"""

import asyncio
import os
import sys
from decimal import Decimal
from typing import Any

import httpx2

from artefacts.keys import generate_private_key, public_key_to_text
from customer_agent.provider_client import MandateAuth, ToolRefused, call, connect
from customer_agent.trust import registered_providers, verified_profile

MOCKS_URL = os.environ.get("MOCKS_URL", "http://localhost:8100")


def say(actor: str, text: str) -> None:
    print(f"[{actor:^8}] {text}", flush=True)


async def as_customer(http: httpx2.AsyncClient, method: str, path: str, **kwargs: Any) -> Any:
    response = await http.request(method, f"/wallet{path}", **kwargs)
    response.raise_for_status()
    return response.json()


async def main(customer: str) -> None:
    agent_key = generate_private_key()
    async with httpx2.AsyncClient(base_url=MOCKS_URL, timeout=30) as wallet:
        # --- the customer authorises the agent, once ---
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
            f"Mandat erteilt: Depot eröffnen und kaufen, Indexfonds, höchstens "
            f"{mandate['max_per_order']} € je Auftrag, {mandate['max_total']} € gesamt.",
        )

        # --- the agent finds and verifies a provider ---
        entry = (await registered_providers(MOCKS_URL))[0]
        profile = await verified_profile(entry)
        say(
            "Agent",
            f"Anbieter geprüft: {profile.name} (Aufsicht {profile.supervisor}, "
            f"Register {profile.register_number}).",
        )

        async with connect(profile.public_endpoint) as public:
            models = await call(public, "list_depot_models")
            products = await call(public, "list_products", tracked_index="MSCI World")
        product = min(products, key=lambda p: Decimal(p["ter"]))
        say(
            "Agent",
            f"Depotmodell {models[0]['name']}, günstigstes MSCI-World-Produkt: "
            f"{product['name']} (TER {product['ter']} %).",
        )

        # --- the agent acts under the mandate ---
        auth = MandateAuth(
            mandate_token=issued["token"],
            mandate_id=mandate["id"],
            provider_id=profile.provider_id,
            agent_key=agent_key,
        )
        async with connect(profile.transaction_endpoint, auth) as provider:
            case = await call(provider, "start_depot_opening", depot_model=models[0]["id"])
            say(
                "Agent",
                f"Fall {case['case_id']} gestartet, nächster Schritt: {case['next_actions']}.",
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

            order = await call(
                provider,
                "place_order",
                case_id=case["case_id"],
                isin=product["isin"],
                side="buy",
                amount="200",
            )
            say("Anbieter", f"Kauf über 200 €: {order['status']}.")

            order = await call(
                provider,
                "place_order",
                case_id=case["case_id"],
                isin=product["isin"],
                side="buy",
                amount="900",
            )
            say("Anbieter", f"Kauf über 900 €: {order['status']}. {' '.join(order['reasons'])}")

            # --- the provider asked the customer directly; the customer decides in the wallet ---
            requests = await as_customer(
                wallet, "GET", f"/customers/{customer}/confirmation-requests"
            )
            pending = next(r for r in requests if r["status"] == "pending")
            say("Wallet", f"Freigabeanfrage von {pending['provider_name']}: {pending['summary']}")
            await as_customer(wallet, "POST", f"/confirmation-requests/{pending['id']}/approval")
            say("Kunde", "In der Wallet freigegeben.")

            order = await call(provider, "get_order", order_id=order["order_id"])
            say("Anbieter", f"Kauf über 900 €: {order['status']}.")

        for note in await as_customer(wallet, "GET", f"/customers/{customer}/notifications"):
            say("Wallet", f"{note['provider_name']}: {note['message']}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "anna"))
