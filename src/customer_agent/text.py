"""Blocks of a reply as plain text, for the command line. German, like everything a person reads."""

from customer_agent.assistant import (
    Block,
    CaseBlock,
    ComparisonBlock,
    OrderBlock,
    SimulationBlock,
    TextBlock,
    VerificationBlock,
)
from customer_agent.comparison import euro, percent, table


def render(block: Block) -> str:
    match block:
        case TextBlock():
            return f"[ Agent  ] {block.text}"
        case VerificationBlock():
            return "\n".join(
                f"[ Agent  ] Geprüft: {item.name}, {item.detail}."
                if item.trusted
                else f"[ Agent  ] Verworfen: „{item.name}“ ({item.endpoint}): {item.detail}."
                for item in block.items
            )
        case ComparisonBlock():
            return _comparison(block)
        case SimulationBlock():
            return _simulation(block)
        case CaseBlock():
            depot = f" Depot {block.depot_number}." if block.depot_number else ""
            notes = " ".join(block.notes)
            return f"[Anbieter] {block.provider}: Status {block.status}.{depot} {notes}"
        case OrderBlock():
            verb = "Kauf" if block.side == "buy" else "Verkauf"
            return (
                f"[Anbieter] {block.provider}: {verb} über {euro(block.amount)}, {block.product}: "
                f"{block.status}. {' '.join(block.reasons)}"
            )


def _comparison(block: ComparisonBlock) -> str:
    rows = [
        ["Depoteröffnung", *(euro(p.opening_fee) for p in block.providers)],
        ["Depotführung pro Jahr", *(euro(p.yearly_fee) for p in block.providers)],
    ]
    for row in block.indices:
        cells = row.products
        rows += [
            [f"{row.index}: Produkt", *(c.name if c else "nicht im Angebot" for c in cells)],
            ["  laufende Kosten (TER)", *(percent(c.ter) if c else "" for c in cells)],
            ["  Kaufkosten", *(percent(c.buy_cost) if c else "" for c in cells)],
            ["  Verkaufskosten", *(percent(c.sell_cost) if c else "" for c in cells)],
        ]
    unique = "\n".join(
        f"Nur bei {p.name}: {', '.join(p.unique_products) or 'keine'}" for p in block.providers
    )
    header = ["", *(p.name for p in block.providers)]
    return f"\nVergleich der Depots\n{table(header, rows)}\n\n{unique}\n"


def _simulation(block: SimulationBlock) -> str:
    def figures(*path: str) -> list[str]:
        cells = []
        for entry in block.entries:
            value = entry.simulation
            for key in path:
                value = value[key] if value else None
            cells.append(euro(value) if value is not None else "")
        return cells

    rows = [
        ["Produkt", *(entry.product or "nicht im Angebot" for entry in block.entries)],
        ["Einzahlungen", *figures("summary", "contributions")],
        ["Endwert", *figures("summary", "end_value")],
        ["Kaufkosten", *figures("costs", "purchase")],
        ["Depotgebühren", *figures("costs", "depot")],
        ["Ergebnis nach Kosten", *figures("summary", "result")],
    ]
    header = ["", *(entry.provider for entry in block.entries)]
    notices = "\n".join(f"[Hinweis ] {notice}" for notice in block.notices)
    return f"\n{block.title} (historisch)\n{table(header, rows)}\n\n{notices}\n"
