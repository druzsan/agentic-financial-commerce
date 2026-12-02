"""Blocks of a reply as plain text, for the command line. German, like everything a person reads."""

from customer_agent.assistant import (
    Block,
    CaseBlock,
    ComparisonBlock,
    OrderBlock,
    PortraitBlock,
    ProductCell,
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
        case PortraitBlock():
            return _portraits(block)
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


def _portraits(block: PortraitBlock) -> str:
    lines = []
    for provider in block.providers:
        facts = "; ".join(f"{fact.label}: {fact.value}" for fact in provider.facts)
        lines.append(f"\n{provider.name} über sich: „{provider.summary}“\n  {facts}")
    return "\n".join(lines) + "\n"


def _product(cell: ProductCell) -> str:
    volume = ""
    if cell.fund_volume_million_eur:
        millions = f"{cell.fund_volume_million_eur:,.0f}".replace(",", ".")
        volume = f", Fondsvolumen {millions} Mio. €"
    risk = f", Risikoindikator {cell.risk_indicator} von 7" if cell.risk_indicator else ""
    only_here = ", nur bei diesem Anbieter" if cell.exclusive else ""
    description = f": {cell.description}" if cell.description else ""
    return (
        f"{cell.name} (laufend {percent(cell.ter)}, Kauf {percent(cell.buy_cost)}, "
        f"Verkauf {percent(cell.sell_cost)}{volume}{risk}{only_here}){description}"
    )


def _comparison(block: ComparisonBlock) -> str:
    rows = [
        ["Depoteröffnung", *(euro(p.opening_fee) for p in block.providers)],
        ["Depotführung pro Jahr", *(euro(p.yearly_fee) for p in block.providers)],
    ]
    lines = []
    for row in block.rows:
        lines.append(f"{row.label}:")
        for provider, cells in zip(block.providers, row.cells, strict=True):
            offered = "; ".join(_product(cell) for cell in cells) or "nicht im Angebot"
            lines.append(f"  {provider.name}: {offered}")
    lines += [f"Nicht berücksichtigt: {entry.name} ({entry.reason})" for entry in block.left_out]
    header = ["", *(p.name for p in block.providers)]
    return f"\n{block.title}\n" + table(header, rows) + "\n\n" + "\n".join(lines) + "\n"


def _simulation(block: SimulationBlock) -> str:
    """One row per line of the chart: a product in a depot and what became of the payments."""
    # Purchase costs are taken from what is paid in, so the end value already reflects them:
    # result = end value - contributions - depot fees.
    header = [
        "",
        "Einzahlungen",
        "davon Kaufkosten",
        "Endwert",
        "Depotgebühren",
        "Ergebnis nach Kosten",
    ]
    rows = [
        [
            entry.label,
            euro(entry.simulation["summary"]["contributions"]),
            euro(entry.simulation["costs"]["purchase"]),
            euro(entry.simulation["summary"]["end_value"]),
            euro(entry.simulation["costs"]["depot"]),
            euro(entry.simulation["summary"]["result"]),
        ]
        for entry in block.entries
    ]
    notices = "\n".join(f"[Hinweis ] {notice}" for notice in block.notices)
    return f"\n{block.title} (historisch)\n{table(header, rows)}\n\n{notices}\n"
