"""Manual terminal demo of the Dialog Manager (LSC-009) with live Groq calls.

Classifies the first message, then runs the Dialog Manager loop and prints each
state transition until it routes to the Planner or Dispatch.
"""

from agents.conversational import (
    build_classification_chain,
    classify_issue,
    create_chat_model,
)
from agents.dialog_manager import (
    ask_probe,
    build_dialog_chain,
    route_after_dm,
    run_dialog_manager,
)
from langchain_core.messages import HumanMessage


def _print_transition(state: dict, route: str) -> None:
    slots = ", ".join(f"{slot.name}={slot.value or '-'}" for slot in state["slots"])
    print(f"  [state] probe_count={state['probe_count']} route={route}")
    print(f"  [state] slots: {slots}")


def main() -> None:
    model = create_chat_model()
    classification_chain = build_classification_chain(model)
    dialog_chain = build_dialog_chain(model)

    message = input("Describe your laptop issue: ")
    result = classify_issue(message, classification_chain)
    print(f"  [state] classification: {result.model_dump_json()}")

    state: dict = {
        "messages": [HumanMessage(message)],
        "category": result.category.value,
        "intent": result.intent,
        "intent_confidence": result.confidence,
        "entities": result.entities,
        "hardware_suspected": result.hardware_suspected,
        "severity": None,
        "device": {},
        "slots": [],
        "probe_count": 0,
    }

    while True:
        state.update(run_dialog_manager(state, dialog_chain))
        route = route_after_dm(state)
        _print_transition(state, route)
        if route != "ask_probe":
            print(f"\nHanding off to: {route}")
            return

        update = ask_probe(state)
        state.update({k: v for k, v in update.items() if k != "messages"})
        state["messages"] = [*state["messages"], *update["messages"]]
        print(f"\nAssistant: {update['messages'][0].content}")
        state["messages"].append(HumanMessage(input("You: ")))


if __name__ == "__main__":
    main()
