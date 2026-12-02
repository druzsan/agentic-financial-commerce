"""The mock service: one application that serves all stand-ins."""

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mocks.backends import DepotSystem, backend_router
from mocks.register import Register, directory_router, register_router
from mocks.wallet import Wallet, wallet_router

UI_ORIGINS = "http://localhost:8080,http://localhost:5173"


def create_app() -> FastAPI:
    register = Register.from_file(Path(os.environ["MOCKS_REGISTER_FILE"]))
    app = FastAPI(title="Mocks: wallet, trust register, directory, screening, depot system")
    # The wallet view runs in the browser on another address; only it may call from there.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.environ.get("UI_ORIGINS", UI_ORIGINS).split(","),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(register_router(register))
    app.include_router(directory_router(Path(os.environ["MOCKS_DIRECTORY_FILE"])))
    app.include_router(wallet_router(Wallet(register)))
    app.include_router(backend_router(DepotSystem()))

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
