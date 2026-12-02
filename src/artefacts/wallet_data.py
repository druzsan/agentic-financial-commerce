"""Data a wallet releases to a provider under a mandate.

Identity data is issued by the state. The customer profile is declared and signed by the
customer once and reused, so that no agent has to type it in.
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from artefacts.vocabulary import ProductClass


class Identity(BaseModel):
    model_config = ConfigDict(frozen=True)

    given_name: str
    family_name: str
    birth_date: date
    nationality: str
    address: str


class CustomerProfile(BaseModel):
    model_config = ConfigDict(frozen=True)

    tax_id: str
    tax_residencies: frozenset[str]
    """Country codes of all tax residencies."""
    pep_self_declared: bool
    own_account: bool
    """Whether the customer acts on their own account."""
    experienced_with: frozenset[ProductClass]
    """Product classes the customer has knowledge of and experience with."""
    reference_iban: str
    signed_at: datetime


class CustomerData(BaseModel):
    model_config = ConfigDict(frozen=True)

    customer_id: str
    identity: Identity
    profile: CustomerProfile
