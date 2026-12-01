"""The customer's agent as a small web service, for the chat view of the user interface.

One conversation per customer, kept in memory. The agent has one key pair; a customer issues a
mandate to that key in the wallet.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from artefacts.keys import derive_demo_key, public_key_to_text
from customer_agent.assistant import Assistant, Reply

UI_ORIGINS = "http://localhost:8080,http://localhost:5173"


class Message(BaseModel):
    text: str


def create_app() -> FastAPI:
    mocks_url = os.environ.get("MOCKS_URL", "http://localhost:8100")
    agent_key = derive_demo_key("customer-agent")
    conversations: dict[str, Assistant] = {}

    app = FastAPI(title="Customer agent")
    # The chat view runs in the browser on another address; only it may call from there.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.environ.get("UI_ORIGINS", UI_ORIGINS).split(","),
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.get("/agent/key")
    async def key() -> dict[str, str]:
        """The agent's public key, to which a customer issues a mandate."""
        return {"public_key": public_key_to_text(agent_key.public_key())}

    @app.post("/agent/customers/{customer}/messages")
    async def message(customer: str, body: Message) -> Reply:
        assistant = conversations.setdefault(customer, Assistant(customer, mocks_url, agent_key))
        return await assistant.handle(body.text)

    @app.delete("/agent/customers/{customer}", status_code=204)
    async def forget(customer: str) -> None:
        """Start the conversation with this customer from scratch."""
        conversations.pop(customer, None)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
