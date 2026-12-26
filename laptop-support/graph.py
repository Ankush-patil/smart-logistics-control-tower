"""LangGraph orchestration for the Laptop Support Copilot."""

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph

from agents.conversational import classify_issue
from agents.dialog_manager import (
    ask_probe,
    make_dialog_manager_agent,
    route_after_dm,
)
from state import SupportState


def route_entry(state: SupportState):
    """Classify new cases or reuse an existing classification."""

    if state.get("category"):
        return "dialog_manager"

    return "classify"


def make_classify_node(chain):
    """Create a classification node using the supplied chain."""

    def classify_node(state: SupportState):
        messages = state.get("messages", [])

        customer_message = next(
            (
                message
                for message in reversed(messages)
                if isinstance(message, HumanMessage)
            ),
            None,
        )

        if customer_message is None:
            raise ValueError("Customer message is required.")

        if not isinstance(customer_message.content, str):
            raise ValueError("Customer message must contain text.")

        if chain is None:
            raise ValueError("Classification chain is required.")

        result = classify_issue(customer_message.content, chain)

        return {
            "category": result.category.value,
            "intent": result.intent.value,
            "intent_confidence": result.confidence,
            "entities": result.entities.model_dump(exclude_none=True),
            "hardware_suspected": result.hardware_suspected,
        }

    return classify_node


def build_graph(checkpointer=None, classification_chain=None):
    """Build and compile the support workflow."""

    builder = StateGraph(SupportState)

    # 1. Register nodes
    builder.add_node(
        "classify",
        make_classify_node(classification_chain),
    )

    builder.add_node(
        "dialog_manager",
        make_dialog_manager_agent(),
    )

    builder.add_node(
        "ask_probe",
        ask_probe,
    )

    # 2. Choose the entry route
    builder.add_conditional_edges(
        START,
        route_entry,
        {
            "classify": "classify",
            "dialog_manager": "dialog_manager",
        },
    )

    # 3. Connect classification to Dialog Manager
    builder.add_edge(
        "classify",
        "dialog_manager",
    )

    # 4. Choose the route after Dialog Manager
    builder.add_conditional_edges(
        "dialog_manager",
        route_after_dm,
        {
            "ask_probe": "ask_probe",
            "planner": END,
            "dispatch": END,
        },
    )

    # 5. End the turn after asking a question
    builder.add_edge(
        "ask_probe",
        END,
    )

    # 6. Compile with optional checkpointing
    return builder.compile(checkpointer=checkpointer)