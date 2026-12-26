from langgraph.graph import StateGraph, START, END
from agents.dialog_manager import (
    ask_probe,
    make_dialog_manager_agent,
    route_after_dm,
)


from state import SupportState


def build_graph(checkpointer=None):
    builder = StateGraph(SupportState)

    builder.add_node(
        "dialog_manager",
        make_dialog_manager_agent(),
    )

    builder.add_edge(START, "dialog_manager")
    builder.add_node("ask_probe", ask_probe)

    builder.add_conditional_edges(
        "dialog_manager",
        route_after_dm,
        {
            "ask_probe": "ask_probe",
            "planner": END,
            "dispatch": END,
        },
    )

    builder.add_edge("ask_probe", END)

    return builder.compile(checkpointer=checkpointer)