"""The composition root: where ports get their implementations and adapters get mounted."""

import asyncio
import contextlib
import logging
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.transport_security import TransportSecuritySettings
from sqlalchemy.ext.asyncio import create_async_engine

from artefacts.keys import derive_demo_key
from artefacts.provider_profile import ProviderProfile
from gateway.adapters import mcp_tools, rest
from gateway.adapters.postgres import (
    PostgresAuditLog,
    PostgresCases,
    PostgresOneTimeValues,
    PostgresOrders,
    PostgresPrices,
)
from gateway.adapters.remote import RemoteDepotSystem, RemoteScreening, RemoteWallet, SeedCatalog
from gateway.application.authorization import Authorizer
from gateway.application.offers import SimulationService
from gateway.application.onboarding import OnboardingService
from gateway.application.orders import OrderService
from gateway.settings import Seed, Settings

logger = logging.getLogger(__name__)

PUBLIC_PATH = "/public"
TRANSACTION_PATH = "/transactions"
MCP_ENDPOINT = "/mcp"


def now() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return uuid.uuid4().hex


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()  # read from the environment
    seed = Seed.load(settings.seed_file)
    provider = seed.provider

    # --- implementations of the ports ---
    engine = create_async_engine(settings.database_url)
    http = httpx2.AsyncClient(
        base_url=settings.mocks_url, headers={"X-Provider-Id": provider.id}, timeout=10
    )
    wallet = RemoteWallet(http, settings.public_url)
    depot_system = RemoteDepotSystem(http)
    cases, audit = PostgresCases(engine), PostgresAuditLog(engine, now)
    one_time_values = PostgresOneTimeValues(engine)
    wallet_keys: dict[str, Ed25519PublicKey] = {}  # filled at start-up from the wallet

    # --- the core ---
    authorizer = Authorizer(
        provider_id=provider.id,
        trusted_wallet_keys=wallet_keys.get,
        wallet=wallet,
        one_time_values=one_time_values,
        audit=audit,
        clock=now,
    )
    onboarding = OnboardingService(
        provider_name=provider.name,
        depot_models=frozenset(model.id for model in seed.depot_models),
        authorizer=authorizer,
        cases=cases,
        audit=audit,
        wallet=wallet,
        screening=RemoteScreening(http),
        depot_system=depot_system,
        clock=now,
        new_id=new_id,
    )
    orders = OrderService(
        authorizer=authorizer,
        trusted_wallet_keys=wallet_keys.get,
        cases=cases,
        orders=PostgresOrders(engine),
        audit=audit,
        wallet=wallet,
        depot_system=depot_system,
        catalog=SeedCatalog(seed),
        one_time_values=one_time_values,
        clock=now,
        new_id=new_id,
    )

    # --- the adapters towards agents ---
    profile = ProviderProfile(
        provider_id=provider.id,
        name=provider.name,
        colour=provider.colour,
        supervisor=provider.supervisor,
        register_number=provider.register_number,
        public_endpoint=f"{settings.public_url}{PUBLIC_PATH}{MCP_ENDPOINT}",
        transaction_endpoint=f"{settings.public_url}{TRANSACTION_PATH}{MCP_ENDPOINT}",
    )
    simulations = SimulationService(
        products={product.isin: product for product in seed.products},
        yearly_depot_fee=seed.depot_model().yearly_fee,
        prices=PostgresPrices(engine),
    )
    provider_key = derive_demo_key(settings.signing_key_label or f"provider:{provider.id}")
    public_mcp = mcp_tools.public_server(seed, profile, simulations, provider_key, now)
    transaction_mcp = mcp_tools.transaction_server(provider.name, onboarding, orders)

    # Requests are accepted only under the gateway's own public name (and locally).
    accepted_hosts = TransportSecuritySettings(
        allowed_hosts=[urlsplit(settings.public_url).netloc, "localhost:*", "127.0.0.1:*"]
    )

    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        wallet_keys.update(await _eventually(wallet.trusted_keys))
        async with public_mcp.session_manager.run(), transaction_mcp.session_manager.run():
            yield
        await http.aclose()
        await engine.dispose()

    app = FastAPI(title=f"Agent gateway of {provider.name}", lifespan=lifespan)
    # The back-office views run in the browser on another address; only they may call from there.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ui_origins.split(","),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    for path, server in ((PUBLIC_PATH, public_mcp), (TRANSACTION_PATH, transaction_mcp)):
        # Stateless: every tool call is an independent HTTP request, as in the 2026 protocol.
        mcp_app = server.streamable_http_app(
            stateless_http=True,
            json_response=True,
            streamable_http_path=MCP_ENDPOINT,
            transport_security=accepted_hosts,
        )
        app.mount(path, mcp_app)
    app.include_router(rest.wallet_router(orders))
    app.include_router(rest.back_office_router(onboarding, audit))
    rest.install_error_handlers(app)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "provider": provider.name}

    return app


async def _eventually[T](fetch: Callable[[], Awaitable[T]]) -> T:
    """Call ``fetch`` until the other service is up; services start in no fixed order."""
    for attempt in range(30):
        try:
            return await fetch()
        except httpx2.HTTPError:
            logger.info("waiting for the mock service (attempt %s)", attempt + 1)
            await asyncio.sleep(1)
    raise RuntimeError("mock service did not become available")
