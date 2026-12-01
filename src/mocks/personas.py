"""Scripted customers. Each one triggers a different path through the process."""

from datetime import date, datetime, timedelta

from artefacts.vocabulary import ProductClass
from artefacts.wallet_data import CustomerData, CustomerProfile, Identity

EXPERIENCED = frozenset({ProductClass.INDEX_FUND, ProductClass.MANAGED_EQUITY_FUND})
PEP_FAMILY_NAMES = frozenset({"Brandt"})
"""Family names the screening mock reports as politically exposed."""


def _persona(
    customer_id: str,
    family_name: str,
    profile_signed_at: datetime,
    *,
    birth_date: date = date(1990, 5, 17),
    tax_residencies: frozenset[str] = frozenset({"DE"}),
    experienced_with: frozenset[ProductClass] = EXPERIENCED,
) -> CustomerData:
    return CustomerData(
        customer_id=customer_id,
        identity=Identity(
            given_name=customer_id.capitalize(),
            family_name=family_name,
            birth_date=birth_date,
            nationality="DE",
            address="Musterstraße 1, 60311 Frankfurt am Main",
        ),
        profile=CustomerProfile(
            tax_id="12345678901",
            tax_residencies=tax_residencies,
            pep_self_declared=False,
            own_account=True,
            experienced_with=experienced_with,
            reference_iban="DE02120300000000202051",
            signed_at=profile_signed_at,
        ),
    )


def personas(now: datetime) -> dict[str, CustomerData]:
    """All personas, with customer profiles signed a month before ``now``."""
    signed = now - timedelta(days=30)
    everyone = (
        # Clean case with experience: the happy path.
        _persona("anna", "Albrecht", signed),
        # Reported as politically exposed by the screening: back-office review.
        _persona("bernd", "Brandt", signed),
        # No experience with any product class: appropriateness warning.
        _persona("clara", "Conrad", signed, experienced_with=frozenset()),
        # Also tax resident in the US: rejected in the agent channel.
        _persona("dana", "Dietrich", signed, tax_residencies=frozenset({"DE", "US"})),
        # A minor: rejected in the agent channel.
        _persona("emil", "Engel", signed, birth_date=date(now.year - 12, 1, 1)),
    )
    return {data.customer_id: data for data in everyone}
