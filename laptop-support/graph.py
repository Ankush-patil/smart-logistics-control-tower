"""LangGraph orchestration for the Laptop Support Copilot."""

from agents.conversational import classify_issue
from agents.dialog_manager import (
    ask_probe,
    make_dialog_manager_agent,
    route_after_dm,
)
from agents.planner import make_planner_node
from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph
from state import SupportState
from tool_budget import execute_budgeted_tool
from memory import make_customer_memory_node
#from agents.dispatch import make_dispatch_node

def route_entry(state: SupportState):
    if state.get("plan"):
        if state.get("resolved") is False:
            return "dispatch"

        if state.get("resolved") is True:
            return "close"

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
            "trace": ["classify"],
        }

    return classify_node


# connect a fake Planner node and test the software route, as outlined in the previous step.
def fake_planner(state: SupportState) -> dict:
    def fake_knowledge_search():
        return {"article_id": "KB-001"}

    tool_update = execute_budgeted_tool(
        fake_knowledge_search,
        state.get("tool_call_count", 0),
    )

    return {
        **tool_update,
        "plan": {
            "steps": ["Check the Wi-Fi connection."],
            "status": "prepared",
        },
        "trace": ["planner"],
    }


def fake_dispatch(state: SupportState) -> dict:
    """Return a simulated dispatch result."""
    return {
        "dispatch_order": {
            "status": "prepared",
            "issue_category": state.get("category"),
        },
        "trace": ["dispatch"],
        "tool_call_count": state.get("tool_call_count", 0),
        "tool_result": state.get("tool_result"),
    }


def route_after_planner(state: SupportState):
    if state.get("resolved") is False:
        return "dispatch"

    return "end"



def build_graph(
    checkpointer=None,
    classification_chain=None,
    planner_search_fn=None,
    planner_chain=None,
    dispatch_node=None,
    customer_memory_path=None,
):
    """Build and compile the support workflow."""

    builder = StateGraph(SupportState)

    # 1. Register nodes
    builder.add_node(
        "classify",
        make_classify_node(classification_chain),
    )

    dialog_manager = make_dialog_manager_agent()

    def traced_dialog_manager(state: SupportState) -> dict:
        update = dialog_manager(state)

        return {
            **update,
            "trace": ["dialog_manager"],
        }

    builder.add_node(
        "dialog_manager",
        traced_dialog_manager,
    )

    def traced_ask_probe(state: SupportState) -> dict:
        update = ask_probe(state)

        return {
            **update,
            "trace": ["ask_probe"],
        }

    builder.add_node("ask_probe", traced_ask_probe)

    if planner_search_fn is not None and planner_chain is not None:
        builder.add_node(
            "planner",
            make_planner_node(planner_search_fn, planner_chain),
        )
    else:
        builder.add_node("planner", fake_planner)

    if dispatch_node is not None:
        builder.add_node("dispatch", dispatch_node)
    else:
        builder.add_node("dispatch", fake_dispatch)

    if customer_memory_path is not None:
        builder.add_node(
            "customer_memory",
            make_customer_memory_node(customer_memory_path),
        )

    # 2. Choose the entry route
    if customer_memory_path is not None:
        builder.add_edge(START, "customer_memory")

        builder.add_conditional_edges(
            "customer_memory",
            route_entry,
            {
                "classify": "classify",
                "dialog_manager": "dialog_manager",
                "dispatch": "dispatch",
                "close": END,
            },
        )
    else:
        builder.add_conditional_edges(
            START,
            route_entry,
            {
                "classify": "classify",
                "dialog_manager": "dialog_manager",
                "dispatch": "dispatch",
                "close": END,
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
            "planner": "planner",
            "dispatch": "dispatch",
        },
    )

    # 5. End the turn after asking a question
    builder.add_edge(
        "ask_probe",
        END,
    )

    builder.add_conditional_edges(
        "planner",
        route_after_planner,
        {
            "dispatch": "dispatch",
            "end": END,
        },
    )

    builder.add_edge("dispatch", END)

    # 6. Compile with optional checkpointing
    return builder.compile(checkpointer=checkpointer)
