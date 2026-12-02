"""The customer's agent as a small web service, for the chat view of the user interface.

A customer can have several chats and return to older ones. Chats are kept in memory, like
everything on the customer's side of the prototype. The agent has one key pair; a customer
issues a mandate to that key in the wallet.

With an API key for a language model the agent understands free language. Without one it maps
requests to its actions by keywords, which is enough to walk through every scenario.
"""

import os
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pydantic_ai.exceptions import AgentRunError

from artefacts.keys import derive_demo_key, public_key_to_text
from customer_agent.assistant import Assistant, Reply, TextBlock
from customer_agent.language import Conversation, Entry, LanguageAgent, configured_model

UI_ORIGINS = "http://localhost:8080,http://localhost:5173"
TITLE_LENGTH = 60


class Message(BaseModel):
    text: str


class AgentInfo(BaseModel):
    public_key: str
    """The key to which a customer issues a mandate."""
    language_model: str | None
    """The language model in use, or None if the agent works by keywords."""


class ChatSummary(BaseModel):
    id: str
    title: str
    started_at: datetime


class Chat(ChatSummary):
    entries: list[Entry]
    suggestions: list[str]


def summary(conversation: Conversation) -> ChatSummary:
    return ChatSummary(
        id=conversation.id, title=conversation.title, started_at=conversation.started_at
    )


def create_app() -> FastAPI:
    mocks_url = os.environ.get("MOCKS_URL", "http://localhost:8100")
    agent_key = derive_demo_key("customer-agent")
    model = configured_model()
    language = LanguageAgent(model) if model else None
    chats: dict[str, dict[str, Conversation]] = {}

    app = FastAPI(title="Customer agent")
    # The chat view runs in the browser on another address; only it may call from there.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.environ.get("UI_ORIGINS", UI_ORIGINS).split(","),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    def chat_of(customer: str, chat_id: str) -> Conversation:
        conversation = chats.get(customer, {}).get(chat_id)
        if conversation is None:
            raise HTTPException(404, "unknown chat")
        return conversation

    async def answer(conversation: Conversation, text: str) -> Reply:
        if language is None:
            return await conversation.assistant.handle(text)
        try:
            return await language.respond(conversation, text)
        except AgentRunError as problem:
            return Reply(
                blocks=[TextBlock(text=f"Das Sprachmodell hat nicht geantwortet: {problem}")]
            )

    @app.get("/agent")
    async def info() -> AgentInfo:
        return AgentInfo(
            public_key=public_key_to_text(agent_key.public_key()), language_model=model
        )

    @app.get("/agent/customers/{customer}/chats")
    async def list_chats(customer: str) -> list[ChatSummary]:
        """The customer's chats, newest first."""
        return [summary(c) for c in reversed(chats.get(customer, {}).values())]

    @app.post("/agent/customers/{customer}/chats", status_code=201)
    async def start_chat(customer: str) -> ChatSummary:
        conversation = Conversation(Assistant(customer, mocks_url, agent_key))
        chats.setdefault(customer, {})[conversation.id] = conversation
        return summary(conversation)

    @app.get("/agent/customers/{customer}/chats/{chat_id}")
    async def read_chat(customer: str, chat_id: str) -> Chat:
        conversation = chat_of(customer, chat_id)
        return Chat(
            **summary(conversation).model_dump(),
            entries=conversation.entries,
            suggestions=conversation.suggestions,
        )

    @app.post("/agent/customers/{customer}/chats/{chat_id}/messages")
    async def message(customer: str, chat_id: str, body: Message) -> Reply:
        conversation = chat_of(customer, chat_id)
        if not conversation.entries:
            conversation.title = body.text[:TITLE_LENGTH]
        conversation.entries.append(Entry(sender="customer", text=body.text))

        reply = await answer(conversation, body.text)
        if reply.suggestions:
            conversation.suggestions = reply.suggestions
        reply = reply.model_copy(update={"suggestions": conversation.suggestions})
        conversation.entries.append(Entry(sender="agent", reply=reply))
        return reply

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
