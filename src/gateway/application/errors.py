"""Ways a request can fail before any business rule is evaluated."""

from enum import StrEnum


class DenialReason(StrEnum):
    INVALID_MANDATE = "invalid_mandate"
    INVALID_PROOF = "invalid_proof"
    ALREADY_USED = "already_used"
    """A proof or confirmation was presented a second time."""
    MANDATE_REVOKED = "mandate_revoked"
    PROVIDER_NOT_IN_SCOPE = "provider_not_in_scope"
    OPERATION_NOT_IN_MANDATE = "operation_not_in_mandate"
    NOT_YOUR_CASE = "not_your_case"
    INVALID_CONFIRMATION = "invalid_confirmation"
    CONFIRMATION_MISMATCH = "confirmation_mismatch"
    """The confirmation is genuine but does not match what it is used for."""


class AccessDenied(Exception):
    """The request carries no valid authority. Nothing was changed."""

    def __init__(self, reason: DenialReason, detail: str = "") -> None:
        super().__init__(f"{reason.value}: {detail}" if detail else reason.value)
        self.reason = reason


class NotFound(Exception):
    pass


class ProcessViolation(Exception):
    """The request is not allowed at this point of the process."""
