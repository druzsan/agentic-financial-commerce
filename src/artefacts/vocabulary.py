"""Terms that appear inside artefacts and must mean the same to every party."""

from enum import StrEnum


class Operation(StrEnum):
    """What a mandate can authorise an agent to do."""

    OPEN_DEPOT = "open_depot"
    BUY = "buy"
    SELL = "sell"


class ProductClass(StrEnum):
    """Product classes, used for mandate scope and for the appropriateness check."""

    INDEX_FUND = "index_fund"
    MANAGED_EQUITY_FUND = "managed_equity_fund"
    MIXED_FUND = "mixed_fund"
    REAL_ESTATE_FUND = "real_estate_fund"
