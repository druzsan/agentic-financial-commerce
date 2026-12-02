"""The rule set of the provider.

Three groups, one per decision point: accepting the customer's data, the result of the
screening, and an order. References name the legal basis as orientation; the set makes no
claim to legal completeness.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from artefacts.mandate import Mandate
from artefacts.wallet_data import CustomerProfile, Identity
from gateway.domain.orders import OrderSide
from gateway.domain.policy import Basis, Outcome, Rule
from gateway.domain.products import Product

ADULT_AGE = 18
HOME_COUNTRY = "DE"
PROFILE_MAX_AGE = timedelta(days=365)


# --- Accepting identity data and customer profile ---------------------------------------


@dataclass(frozen=True)
class IdentityContext:
    identity: Identity
    profile: CustomerProfile
    now: datetime

    @property
    def age(self) -> int:
        today: date = self.now.date()
        born = self.identity.birth_date
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


IDENTITY_RULES: tuple[Rule[IdentityContext], ...] = (
    Rule(
        id="minor",
        outcome=Outcome.REJECT,
        basis=Basis.BUSINESS,
        reference="Depots für Minderjährige nur mit beiden Sorgeberechtigten in der Filiale",
        message="Für Minderjährige ist die Depoteröffnung über einen Agenten nicht möglich.",
        applies=lambda c: c.age < ADULT_AGE,
    ),
    Rule(
        id="us_person",
        outcome=Outcome.REJECT,
        basis=Basis.BUSINESS,
        reference="FATCA; Geschäftspolitik",
        message="Für Personen mit US-Steuerpflicht ist die Depoteröffnung nicht möglich.",
        applies=lambda c: "US" in c.profile.tax_residencies or c.identity.nationality == "US",
    ),
    Rule(
        id="profile_outdated",
        outcome=Outcome.REJECT,
        basis=Basis.BUSINESS,
        reference="Selbstauskünfte dürfen höchstens ein Jahr alt sein",
        message="Das Kundenprofil ist älter als ein Jahr und muss in der Wallet erneuert werden.",
        applies=lambda c: c.now - c.profile.signed_at > PROFILE_MAX_AGE,
    ),
    Rule(
        id="foreign_tax_residency",
        outcome=Outcome.MANUAL_REVIEW,
        basis=Basis.LAW,
        reference="FKAustG (CRS)",
        message="Steuerliche Ansässigkeit außerhalb Deutschlands erfordert eine Prüfung.",
        applies=lambda c: c.profile.tax_residencies != frozenset({HOME_COUNTRY}),
    ),
    Rule(
        id="third_party_account",
        outcome=Outcome.MANUAL_REVIEW,
        basis=Basis.LAW,
        reference="§ 10 Abs. 1 Nr. 2 GwG",
        message="Handeln für einen wirtschaftlich Berechtigten erfordert eine Prüfung.",
        applies=lambda c: not c.profile.own_account,
    ),
)


# --- Result of the screening --------------------------------------------------------------


@dataclass(frozen=True)
class ScreeningContext:
    profile: CustomerProfile
    pep_hit: bool
    sanctions_hit: bool


SCREENING_RULES: tuple[Rule[ScreeningContext], ...] = (
    Rule(
        id="pep",
        outcome=Outcome.MANUAL_REVIEW,
        basis=Basis.LAW,
        reference="§ 15 GwG",
        message="Politisch exponierte Person: verstärkte Sorgfaltspflichten.",
        applies=lambda c: c.pep_hit or c.profile.pep_self_declared,
    ),
    Rule(
        id="sanctions",
        outcome=Outcome.MANUAL_REVIEW,
        basis=Basis.LAW,
        reference="EU-Sanktionsverordnungen",
        message="Möglicher Treffer auf einer Sanktionsliste.",
        applies=lambda c: c.sanctions_hit,
    ),
)


# --- An order -----------------------------------------------------------------------------


@dataclass(frozen=True)
class OrderContext:
    mandate: Mandate
    profile: CustomerProfile
    product: Product
    side: OrderSide
    amount: Decimal
    already_spent: Decimal
    """Sum of earlier purchases under this mandate at this provider."""

    @property
    def is_purchase(self) -> bool:
        return self.side is OrderSide.BUY


ORDER_RULES: tuple[Rule[OrderContext], ...] = (
    Rule(
        id="operation_not_in_mandate",
        outcome=Outcome.CUSTOMER_STEP_UP,
        basis=Basis.MANDATE,
        reference="Mandat: erlaubte Operationen",
        message="Diese Art von Auftrag ist im Mandat nicht enthalten.",
        applies=lambda c: c.side.operation not in c.mandate.operations,
    ),
    Rule(
        id="product_class_not_in_mandate",
        outcome=Outcome.CUSTOMER_STEP_UP,
        basis=Basis.MANDATE,
        reference="Mandat: erlaubte Produktklassen",
        message="Diese Produktklasse ist im Mandat nicht enthalten.",
        applies=lambda c: c.product.product_class not in c.mandate.product_classes,
    ),
    Rule(
        id="above_order_limit",
        outcome=Outcome.CUSTOMER_STEP_UP,
        basis=Basis.MANDATE,
        reference="Mandat: Höchstbetrag je Auftrag",
        message="Der Betrag liegt über dem im Mandat erlaubten Höchstbetrag je Auftrag.",
        applies=lambda c: c.is_purchase and c.amount > c.mandate.max_per_order,
    ),
    Rule(
        id="above_total_budget",
        outcome=Outcome.CUSTOMER_STEP_UP,
        basis=Basis.MANDATE,
        reference="Mandat: Gesamtbudget",
        message="Mit diesem Auftrag wäre das Gesamtbudget des Mandats überschritten.",
        applies=lambda c: c.is_purchase and c.already_spent + c.amount > c.mandate.max_total,
    ),
    Rule(
        id="not_appropriate",
        outcome=Outcome.CUSTOMER_STEP_UP,
        basis=Basis.LAW,
        reference="§ 63 Abs. 10 WpHG",
        message=(
            "Nach Ihren Angaben haben Sie mit dieser Produktklasse keine Kenntnisse und "
            "Erfahrungen. Das Produkt ist für Sie möglicherweise nicht angemessen."
        ),
        applies=lambda c: (
            c.is_purchase and c.product.product_class not in c.profile.experienced_with
        ),
    ),
)
