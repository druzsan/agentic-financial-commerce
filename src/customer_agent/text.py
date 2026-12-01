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
    volume = (
        f", Fondsvolumen {cell.fund_volume_million_eur:,.0f} Mio. €".replace(",", ".")
        if cell.fund_volume_million_eur
        else ""
    )
    return (
        f"{cell.name} (laufend {percent(cell.ter)}, Kauf {percent(cell.buy_cost)}, "
        f"Verkauf {percent(cell.sell_cost)}{volume})"
    )


def _comparison(block: ComparisonBlock) -> str:
    rows = [
        ["Depoteröffnung", *(euro(p.opening_fee) for p in block.providers)],
        ["Depotführung pro Jahr", *(euro(p.yearly_fee) for p in block.providers)],
    ]
    lines = []
    for row in block.rows:
        lines.append(f"{row.label}{f' ({row.hint})' if row.hint else ''}:")
        for provider, cells in zip(block.providers, row.cells, strict=True):
            offered = "; ".join(_product(cell) for cell in cells) or "nicht im Angebot"
            lines.append(f"  {provider.name}: {offered}")
    lines += [f"Nicht berücksichtigt: {entry.name} ({entry.reason})" for entry in block.left_out]
    header = ["", *(p.name for p in block.providers)]
    return "\nVergleich der Depots\n" + table(header, rows) + "\n\n" + "\n".join(lines) + "\n"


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
