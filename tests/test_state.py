from pathlib import Path
import sys

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph


PROJECT_MODULE_DIR = Path(__file__).resolve().parents[1] / "laptop-support"
sys.path.insert(0, str(PROJECT_MODULE_DIR))

from state import Slot, SupportState


def test_slot_defaults_to_empty_required_value() -> None:
    slot = Slot(name="model")

    assert slot.value is None
    assert slot.required is True


def test_support_state_appends_messages_across_graph_nodes() -> None:
    def respond(_: SupportState) -> dict[str, list[AIMessage]]:
        return {"messages": [AIMessage(content="How can I help?")]}

    graph = StateGraph(SupportState)
    graph.add_node("respond", respond)
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)

    result = graph.compile().invoke(
        {"messages": [HumanMessage(content="My laptop is hot")]}
    )

    assert [message.content for message in result["messages"]] == [
        "My laptop is hot",
        "How can I help?",
    ]
