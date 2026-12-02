"""The language model layer, with a scripted model in place of a real one."""

from decimal import Decimal

from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from artefacts.keys import generate_private_key
from customer_agent.assistant import Assistant, CaseBlock, OrderBlock, Reply, TextBlock
from customer_agent.language import Conversation, LanguageAgent
from customer_agent.provider_client import ToolRefused


class RecordingAssistant(Assistant):
    """An agent whose actions answer from a script and record how they were called."""

    def __init__(self) -> None:
        super().__init__("anna", "http://unused", generate_private_key())
        self.calls: list[tuple[object, ...]] = []

    async def status(self) -> Reply:
        self.calls.append(("status",))
        case = CaseBlock(
            provider="Blau Invest", colour="#1f4e9c", status="opened", notes=[], depot_number="1"
        )
        return Reply(blocks=[case, TextBlock(text="Alles erledigt.")], suggestions=["Kaufe ..."])

    async def order(
        self, side: str, amount: Decimal | None, request: str, provider: str = ""
    ) -> Reply:
        self.calls.append(("order", side, amount, request, provider))
        raise ToolRefused("access_denied: mandate_revoked")


def calling(tool: str, **arguments: object) -> FunctionModel:
    """A model that calls one tool and then repeats what the tool returned."""
    offered: list[str] = []

    def script(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        offered[:] = [definition.name for definition in info.function_tools]
        last = messages[-1].parts[-1]
        if isinstance(last, ToolReturnPart):
            return ModelResponse(parts=[TextPart(f"Ergebnis: {last.content}")])
        return ModelResponse(parts=[ToolCallPart(tool, arguments)])

    model = FunctionModel(script)
    model.offered = offered  # type: ignore[attr-defined]
    return model


async def test_the_model_can_choose_among_four_actions_only() -> None:
    model = calling("get_status")
    await LanguageAgent(model).respond(Conversation(RecordingAssistant()), "Wie steht es?")
    assert model.offered == ["compare_depots", "open_depot", "place_order", "get_status"]  # type: ignore[attr-defined]


async def test_structured_blocks_come_from_the_action_and_text_from_the_model() -> None:
    assistant = RecordingAssistant()
    reply = await LanguageAgent(calling("get_status")).respond(
        Conversation(assistant), "Wie steht es um mein Depot?"
    )

    assert assistant.calls == [("status",)]
    case, text = reply.blocks
    assert isinstance(case, CaseBlock)  # shown to the customer exactly as the provider reported
    assert isinstance(text, TextBlock)
    assert "Alles erledigt." in text.text  # the model saw the action's text and answered
    assert reply.suggestions == ["Kaufe ..."]


async def test_a_refusal_of_the_provider_reaches_the_model_as_an_answer() -> None:
    assistant = RecordingAssistant()
    model = calling("place_order", side="buy", amount_in_euro="200", product_name="WORLD")
    reply = await LanguageAgent(model).respond(Conversation(assistant), "Kaufe für 200 €")

    assert assistant.calls == [("order", "buy", Decimal("200"), "WORLD", "")]
    assert not any(isinstance(block, OrderBlock) for block in reply.blocks)
    (text,) = reply.blocks
    assert isinstance(text, TextBlock)
    assert "mandate_revoked" in text.text


async def test_the_conversation_is_remembered() -> None:
    conversation = Conversation(RecordingAssistant())
    agent = LanguageAgent(calling("get_status"))
    await agent.respond(conversation, "Erste Frage")
    first = len(conversation.history)
    await agent.respond(conversation, "Zweite Frage")
    assert first > 0
    assert len(conversation.history) > first
