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
    given_name: str | None = None,
    pep_self_declared: bool = False,
) -> CustomerData:
    return CustomerData(
        customer_id=customer_id,
        identity=Identity(
            given_name=given_name or customer_id.capitalize(),
            family_name=family_name,
            birth_date=birth_date,
            nationality="DE",
            address="Musterstraße 1, 60311 Frankfurt am Main",
        ),
        profile=CustomerProfile(
            tax_id="12345678901",
            tax_residencies=tax_residencies,
            pep_self_declared=pep_self_declared,
            own_account=True,
            experienced_with=experienced_with,
            reference_iban="DE02120300000000202051",
            signed_at=profile_signed_at,
        ),
    )


def new_customer(
    customer_id: str,
    *,
    given_name: str,
    family_name: str,
    birth_date: date,
    us_tax_resident: bool,
    politically_exposed: bool,
    experienced_with: frozenset[ProductClass],
    now: datetime,
) -> CustomerData:
    """A customer made up during a demo: their profile is declared and signed right now."""
    residencies = frozenset({"DE", "US"}) if us_tax_resident else frozenset({"DE"})
    return _persona(
        customer_id,
        family_name,
        now,
        birth_date=birth_date,
        tax_residencies=residencies,
        experienced_with=experienced_with,
        given_name=given_name,
        pep_self_declared=politically_exposed,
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
