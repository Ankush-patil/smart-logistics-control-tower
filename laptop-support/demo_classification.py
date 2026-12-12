"""Manual demonstration of live laptop issue classification."""

from agents.conversational import (
    build_classification_chain,
    classify_issue,
    create_chat_model,
)


def main() -> None:
    model = create_chat_model()
    chain = build_classification_chain(model)

    message = input("Describe your laptop issue: ")

    result = classify_issue(message, chain)

    print("\nClassification Result:")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
