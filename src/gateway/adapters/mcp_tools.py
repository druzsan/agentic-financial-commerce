"""The MCP adapter: the gateway as agents see it.

Two servers, on purpose. The public one needs no authority and returns no personal data; the
transactional one requires a mandate with every call. An agent can connect to the public one
while it compares providers and add the transactional one only for the provider it chose.

This module only translates. Every tool calls one use case of the application layer.
"""

from collections.abc import Awaitable, Callable, Coroutine
from datetime import datetime
from decimal import Decimal
from functools import wraps
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel

from artefacts.attestation import issue_attestation
from artefacts.provider_profile import ProviderProfile, issue_provider_profile
from artefacts.vocabulary import ProductClass
from gateway.application.authorization import AgentCredentials
from gateway.application.errors import AccessDenied, DenialReason, NotFound, ProcessViolation
from gateway.application.offers import SimulationService
from gateway.application.onboarding import OnboardingService
from gateway.application.orders import OrderService
from gateway.application.views import CaseView, OrderView
from gateway.domain.orders import OrderSide
from gateway.domain.products import Product
from gateway.domain.simulation import Position, Simulation
from gateway.ports import Clock
from gateway.settings import About, DepotModel, Seed

MANDATE_HEADER = "agent-mandate"
PROOF_HEADER = "agent-proof"


PAST_PERFORMANCE_NOTICE = (
    "Frühere Wertentwicklungen sind kein verlässlicher Indikator für die künftige Wertentwicklung."
)
METHOD_NOTICE = (
    "Berechnung mit historischen Monatsendkursen. Kaufkosten und Depotgebühren dieses Anbieters "
    "sind berücksichtigt; laufende Produktkosten sind bereits in den Kursen enthalten."
)
DEMO_NOTICE = "Demodaten: Kurse und Konditionen sind synthetisch."


class SignedProfile(BaseModel):
    profile: ProviderProfile
    token: str
    """The profile as a signed token, to be verified against the trust register."""


class Portrait(BaseModel):
    """The provider in its own words, with the key figures behind them."""

    provider_id: str
    provider_name: str
    colour: str
    about: About
    notice: str


class AttestedPortrait(BaseModel):
    portrait: Portrait
    attestation: str
    """Signature of the provider over the portrait, to be verified against the trust register."""


class SimulationReport(BaseModel):
    """A simulation with everything an agent needs to show it under the provider's name."""

    provider_id: str
    provider_name: str
    colour: str
    depot_model: str
    simulation: Simulation
    notices: tuple[str, ...]
    """Texts that must be shown with the figures, in German."""


class AttestedSimulation(BaseModel):
    report: SimulationReport
    attestation: str
    """Signature of the provider over the report, to be verified against the trust register."""


def public_server(
    seed: Seed,
    profile: ProviderProfile,
    simulations: SimulationService,
    provider_key: Ed25519PrivateKey,
    clock: Clock,
) -> MCPServer:
    server = MCPServer(
        f"{seed.provider.name} (public)",
        instructions=(
            "Public information of a fund company: who it is and what it offers. "
            "No authority is needed and no personal data is processed here. "
            "Texts for customers are in German."
        ),
    )

    @server.tool()
    async def get_provider_profile() -> SignedProfile:
        """Who this provider is. Verify the token against the trust register before trusting it."""
        now: datetime = clock()
        return SignedProfile(
            profile=profile, token=issue_provider_profile(profile, provider_key, now=now)
        )

    @server.tool()
    async def get_provider_portrait() -> AttestedPortrait:
        """How this provider presents itself, for introducing it to a customer.

        A short summary in German that may be quoted as the provider's own statement, and key
        figures: founding year, customers, assets, client groups, partner banks. Facts for
        comparing depots and products come from the other tools.
        """
        portrait = Portrait(
            provider_id=seed.provider.id,
            provider_name=seed.provider.name,
            colour=seed.provider.colour,
            about=seed.about,
            notice=DEMO_NOTICE,
        )
        attestation = issue_attestation(
            portrait.model_dump(mode="json"),
            issuer_id=seed.provider.id,
            issuer_key=provider_key,
            now=clock(),
        )
        return AttestedPortrait(portrait=portrait, attestation=attestation)

    @server.tool()
    async def list_depot_models() -> list[DepotModel]:
        """Depot models with their fees in euro."""
        return list(seed.depot_models)

    @server.tool()
    async def list_products(
        product_class: ProductClass | None = None, tracked_index: str | None = None
    ) -> list[Product]:
        """Products that can be held in a depot here, optionally filtered.

        Use `tracked_index` (for example "MSCI World") to find comparable index products.
        """
        return [
            product
            for product in seed.products
            if product_class in (None, product.product_class)
            and tracked_index in (None, product.tracked_index)
        ]

    if not seed.simulation:
        # The list of tools is what a provider offers: an agent sees that this one is missing.
        return server

    @server.tool()
    @reporting_refusals
    async def simulate_portfolio(positions: list[Position], years: int = 10) -> AttestedSimulation:
        """What a simple portfolio would have become here, with this provider's costs.

        Each position names a product by ISIN with a one-off amount, a monthly rate, or both,
        in euro. The calculation is historical and makes no forecast. Send the same positions
        to several providers to compare them. The result is data for charts and tables: show
        it under the provider's name and colour, together with the notices.
        """
        report = SimulationReport(
            provider_id=seed.provider.id,
            provider_name=seed.provider.name,
            colour=seed.provider.colour,
            depot_model=seed.depot_model().name,
            simulation=await simulations.run(positions, years),
            notices=(PAST_PERFORMANCE_NOTICE, METHOD_NOTICE, DEMO_NOTICE),
        )
        attestation = issue_attestation(
            report.model_dump(mode="json"),
            issuer_id=seed.provider.id,
            issuer_key=provider_key,
            now=clock(),
        )
        return AttestedSimulation(report=report, attestation=attestation)

    return server


def transaction_server(
    provider_name: str, onboarding: OnboardingService, orders: OrderService
) -> MCPServer:
    server = MCPServer(
        f"{provider_name} (transactions)",
        instructions=(
            "Opening a depot and placing orders on behalf of a customer. Every call must carry "
            f"the customer's mandate in the HTTP header '{MANDATE_HEADER}' and a fresh agent "
            f"proof in '{PROOF_HEADER}'. Each answer lists the allowed next actions; calls "
            "outside that list are refused. Personal data is never passed through these tools: "
            "the provider obtains it from the customer's wallet."
        ),
    )

    @server.tool()
    @reporting_refusals
    async def start_depot_opening(depot_model: str, ctx: Context) -> CaseView:
        """Start opening a depot. The mandate must cover depot opening and data release."""
        return await onboarding.start_case(credentials_of(ctx), depot_model)

    @server.tool()
    @reporting_refusals
    async def identify_customer(case_id: str, ctx: Context) -> CaseView:
        """Let the provider obtain identity data and customer profile from the wallet.

        Runs all checks. The case is then cleared, in review by the provider, or rejected.
        """
        return await onboarding.identify(credentials_of(ctx), case_id)

    @server.tool()
    @reporting_refusals
    async def open_depot(case_id: str, ctx: Context) -> CaseView:
        """Conclude the depot contract for a cleared case and get the depot number."""
        return await onboarding.open_depot(credentials_of(ctx), case_id)

    @server.tool()
    @reporting_refusals
    async def get_case(case_id: str, ctx: Context) -> CaseView:
        """Current status of a case and the allowed next actions."""
        return await onboarding.get_case(credentials_of(ctx), case_id)

    @server.tool()
    @reporting_refusals
    async def place_order(
        case_id: str, isin: str, side: OrderSide, amount: Decimal, ctx: Context
    ) -> OrderView:
        """Buy or sell a product for an amount in euro.

        Executed at once if the mandate covers it. Otherwise the order waits and the provider
        asks the customer for confirmation in the wallet; poll `get_order` for the result.
        """
        return await orders.place_order(credentials_of(ctx), case_id, isin, side, amount)

    @server.tool()
    @reporting_refusals
    async def get_order(order_id: str, ctx: Context) -> OrderView:
        """Current status of an order."""
        return await orders.get_order(credentials_of(ctx), order_id)

    return server


def credentials_of(ctx: Context) -> AgentCredentials:
    headers = ctx.headers or {}
    mandate, proof = headers.get(MANDATE_HEADER), headers.get(PROOF_HEADER)
    if not mandate or not proof:
        raise AccessDenied(DenialReason.INVALID_MANDATE, "mandate and proof headers are required")
    return AgentCredentials(mandate_token=mandate, proof_token=proof)


def reporting_refusals[**P, R](
    tool: Callable[P, Awaitable[R]],
) -> Callable[P, Coroutine[Any, Any, R]]:
    """Turn refusals of the core into tool errors an agent can read and act on."""

    @wraps(tool)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return await tool(*args, **kwargs)
        except AccessDenied as error:
            raise ToolError(f"access_denied: {error}") from error
        except ProcessViolation as error:
            raise ToolError(f"not_allowed_now: {error}") from error
        except NotFound as error:
            raise ToolError(f"not_found: {error}") from error
        except ValueError as error:
            raise ToolError(f"invalid_input: {error}") from error

    return wrapper
