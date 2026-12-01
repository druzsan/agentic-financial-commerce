"""The customer's agent as a small web service, for the chat view of the user interface.

One conversation per customer, kept in memory. The agent has one key pair; a customer issues a
mandate to that key in the wallet.

With an API key for a language model the agent understands free language. Without one it maps
requests to its actions by keywords, which is enough to walk through every scenario.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pydantic_ai.exceptions import AgentRunError

from artefacts.keys import derive_demo_key, public_key_to_text
from customer_agent.assistant import Assistant, Reply, TextBlock
from customer_agent.language import Conversation, LanguageAgent, configured_model

UI_ORIGINS = "http://localhost:8080,http://localhost:5173"


class Message(BaseModel):
    text: str


class AgentInfo(BaseModel):
    public_key: str
    """The key to which a customer issues a mandate."""
    language_model: str | None
    """The language model in use, or None if the agent works by keywords."""


def create_app() -> FastAPI:
    mocks_url = os.environ.get("MOCKS_URL", "http://localhost:8100")
    agent_key = derive_demo_key("customer-agent")
    model = configured_model()
    language = LanguageAgent(model) if model else None
    conversations: dict[str, Conversation] = {}

    app = FastAPI(title="Customer agent")
    # The chat view runs in the browser on another address; only it may call from there.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.environ.get("UI_ORIGINS", UI_ORIGINS).split(","),
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.get("/agent")
    async def info() -> AgentInfo:
        return AgentInfo(
            public_key=public_key_to_text(agent_key.public_key()), language_model=model
        )

    @app.post("/agent/customers/{customer}/messages")
    async def message(customer: str, body: Message) -> Reply:
        conversation = conversations.setdefault(
            customer, Conversation(Assistant(customer, mocks_url, agent_key))
        )
        if language is None:
            return await conversation.assistant.handle(body.text)
        try:
            return await language.respond(conversation, body.text)
        except AgentRunError as problem:
            text = f"Das Sprachmodell hat nicht geantwortet: {problem}"
            return Reply(blocks=[TextBlock(text=text)])

    @app.delete("/agent/customers/{customer}", status_code=204)
    async def forget(customer: str) -> None:
        """Start the conversation with this customer from scratch."""
        conversations.pop(customer, None)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
