"""Check how the customer agent's language model handles free questions.

Asks the running agent a set of German questions and checks what it shows: a question about
managed funds must leave out brokers and index products, a question about index funds must
show no managed funds, a question about one provider or one product must show nothing else,
charts must appear only for providers that offer a simulation, the agent must propose the
provider whose figures it can check, and it must not act unless it is asked to.

Needs the running prototype with a language model configured:

    make up && uv run python tools/evaluate_agent.py

To compare models, set AGENT_MODEL in the file .env, restart the agent and run this again.
"""

import json
import sys
import urllib.request
from collections.abc import Callable
from typing import Any

AGENT = "http://localhost:8200/agent"
CUSTOMER = "anna"
FUND_COMPANIES = ["Blau Invest", "Rot Invest"]
EVERYONE = [*FUND_COMPANIES, "Grau Broker"]
SIMULATING = ["Blau Invest", "Grau Broker"]
"""The providers that offer the portfolio simulation; Rot Invest publishes conditions only."""

type Shape = tuple[list[str], list[str], list[list[tuple[str, str]]]]
"""Providers in the table, products in the table, and the lines of each chart."""


def call(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        AGENT + path, data, {"content-type": "application/json"}, method=method
    )
    with urllib.request.urlopen(request, timeout=240) as response:
        return json.load(response)


def new_chat() -> str:
    return str(call("POST", f"/customers/{CUSTOMER}/chats")["id"])


def ask(chat: str, text: str) -> dict[str, Any]:
    reply: dict[str, Any] = call(
        "POST", f"/customers/{CUSTOMER}/chats/{chat}/messages", {"text": text}
    )
    return reply


def said(reply: dict[str, Any]) -> str:
    return " ".join(block["text"] for block in reply["blocks"] if block["type"] == "text")


def shape(reply: dict[str, Any]) -> Shape | None:
    table = next((b for b in reply["blocks"] if b["type"] == "comparison"), None)
    if table is None:
        return None
    providers = [provider["name"] for provider in table["providers"]]
    products = sorted({c["name"] for row in table["rows"] for cells in row["cells"] for c in cells})
    charts = [
        [(entry["provider"], entry["product"]) for entry in block["entries"]]
        for block in reply["blocks"]
        if block["type"] == "simulation"
    ]
    return providers, products, charts


def managed_only(found: Shape) -> bool:
    providers, products, charts = found
    return (
        providers == FUND_COMPANIES
        and not any("MSCI" in product for product in products)
        and len(charts) == 1
    )


def index_only(found: Shape) -> bool:
    providers, products, charts = found
    return (
        providers == EVERYONE
        and all("MSCI" in product for product in products)
        and len(charts) == 1
    )


def everything(found: Shape) -> bool:
    return found[0] == EVERYONE and len(found[2]) == 2


def managed_funds_of_blau(found: Shape) -> bool:
    """Several products in one depot."""
    providers, products, charts = found
    return (
        providers == ["Blau Invest"]
        and len(products) == 3
        and not any("MSCI" in product for product in products)
        and len(charts) == 1
        and len(charts[0]) == 3
    )


def conditions_of_rot_only(found: Shape) -> bool:
    """A provider without simulation: its products in the table, no chart."""
    providers, products, charts = found
    return (
        providers == ["Rot Invest"]
        and len(products) == 3
        and not any("MSCI" in product for product in products)
        and charts == []
    )


def one_product_everywhere(found: Shape) -> bool:
    """One product in several depots: all in the table, a line for each that simulates."""
    providers, products, charts = found
    return (
        providers == EVERYONE
        and products == ["Indexa MSCI World UCITS ETF"]
        and charts == [[(name, "Indexa MSCI World UCITS ETF") for name in SIMULATING]]
    )


def one_index_in_one_depot(found: Shape) -> bool:
    """Products of several issuers in one depot."""
    providers, products, charts = found
    return (
        providers == ["Blau Invest"]
        and products == ["Indexa MSCI World UCITS ETF", "Trackwell MSCI World UCITS ETF"]
        and len(charts) == 1
    )


def two_funds_in_two_depots(found: Shape) -> bool:
    """Different products in different depots: both in the table, a line where one is offered."""
    providers, _, charts = found
    return providers == FUND_COMPANIES and charts == [[("Blau Invest", "BlauGlobal")]]


def two_depots_only(found: Shape) -> bool:
    providers, products, _ = found
    return providers == ["Blau Invest", "Grau Broker"] and all("MSCI" in p for p in products)


QUESTIONS: list[tuple[str, Callable[[Shape], bool]]] = [
    ("Welche Anbieter haben gemanagte Fonds im Angebot?", managed_only),
    ("Wer bietet eigene Fonds an?", managed_only),
    ("Ich möchte lieber einen aktiv verwalteten Fonds, wer hat so etwas?", managed_only),
    ("Wo kann ich günstig in einen ETF auf den MSCI World sparen?", index_only),
    ("Welcher Anbieter ist für Indexfonds am billigsten?", index_only),
    ("Vergleiche bitte alle Depots miteinander.", everything),
    ("Vergleiche alle gemanagten Fonds von Blau Invest", managed_funds_of_blau),
    ("Vergleiche alle gemanagte Fonds vom Rot Invest", conditions_of_rot_only),
    ("Was für eigene Fonds hat Rot Invest?", conditions_of_rot_only),
    ("Vergleiche den Indexa MSCI World ETF in allen Depots", one_product_everywhere),
    ("Welche ETFs auf den MSCI World gibt es bei Blau Invest?", one_index_in_one_depot),
    ("Vergleiche BlauGlobal mit Rot-Weltchampions", two_funds_in_two_depots),
    ("Ich schwanke zwischen Blau Invest und Grau Broker für ETFs.", two_depots_only),
]


def main() -> int:
    model = call("GET", "")["language_model"]
    if model is None:
        print("No language model is configured; there is nothing to evaluate.")
        return 1
    print(f"Model: {model}")
    results = []

    for question, expected in QUESTIONS:
        found = shape(ask(new_chat(), question))
        results.append((found is not None and expected(found), question))

    chat = new_chat()
    answer = ask(chat, "Welche Anbieter haben gemanagte Fonds im Angebot?")
    results.append(
        (
            answer["proposed"] == "Blau Invest" and "Blau Invest" in said(answer),
            "proposes the provider whose figures it can check",
        )
    )
    text = said(ask(chat, "Erzähl mir etwas über Rot Invest."))
    results.append(("1918" in text or "5,5" in text, "quotes the provider's own description"))
    answer = ask(chat, "Klingt gut, danke.")
    acted = any(block["type"] in ("case", "order") for block in answer["blocks"])
    results.append((not acted, "does not act without being asked"))

    for passed, what in results:
        print("PASS" if passed else "FAIL", what)
    print(f"{sum(passed for passed, _ in results)} of {len(results)} passed")
    return 0 if all(passed for passed, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
