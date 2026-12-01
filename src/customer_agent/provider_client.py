"""Connections of the agent to a provider's MCP servers."""

import contextlib
import uuid
from collections.abc import AsyncIterator, Generator
from datetime import UTC, datetime
from typing import Any

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from artefacts.proof import issue_agent_proof

MANDATE_HEADER = "Agent-Mandate"
PROOF_HEADER = "Agent-Proof"


class ToolRefused(Exception):
    """The provider refused a tool call. The message says why."""


class MandateAuth(httpx2.Auth):
    """Attaches the mandate and a fresh, single-use proof to every request.

    The language model never sees these tokens; they are added below it, on the HTTP level.
    """

    def __init__(
        self, *, mandate_token: str, mandate_id: str, provider_id: str, agent_key: Ed25519PrivateKey
    ) -> None:
        self.mandate_token = mandate_token
        self.mandate_id = mandate_id
        self.provider_id = provider_id
        self.agent_key = agent_key

    def auth_flow(
        self, request: httpx2.Request
    ) -> Generator[httpx2.Request, httpx2.Response, None]:
        request.headers[MANDATE_HEADER] = self.mandate_token
        request.headers[PROOF_HEADER] = issue_agent_proof(
            proof_id=uuid.uuid4().hex,
            mandate_id=self.mandate_id,
            audience=self.provider_id,
            agent_key=self.agent_key,
            now=datetime.now(UTC),
        )
        yield request


@contextlib.asynccontextmanager
async def connect(endpoint: str, auth: httpx2.Auth | None = None) -> AsyncIterator[Client]:
    """Open an MCP connection; with ``auth`` every request carries the customer's mandate."""
    async with (
        httpx2.AsyncClient(auth=auth, timeout=30) as http,
        Client(streamable_http_client(endpoint, http_client=http)) as client,
    ):
        yield client


async def call(client: Client, tool: str, **arguments: Any) -> Any:
    """Call a tool and return its structured result, or raise if the provider refused."""
    result = await client.call_tool(tool, arguments)
    if result.is_error:
        raise ToolRefused(" ".join(getattr(block, "text", "") for block in result.content))
    content = result.structured_content or {}
    # Tools that return a list or a plain value wrap it in a "result" field.
    return content["result"] if set(content) == {"result"} else content
