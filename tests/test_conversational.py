"""Tests for the conversational agent prompt template."""

from agents.conversational import CLASSIFICATION_PROMPT
from langchain_core.messages import HumanMessage, SystemMessage
from prompts import CLASSIFICATION_SYSTEM_PROMPT


def test_classification_prompt_contains_system_instructions() -> None:
    messages = CLASSIFICATION_PROMPT.format_messages(
        message="My laptop is overheating."
    )

    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == CLASSIFICATION_SYSTEM_PROMPT


def test_classification_prompt_preserves_customer_message() -> None:
    customer_message = (
        "My MacBook Air M2 gets very hot during video export."
    )

    messages = CLASSIFICATION_PROMPT.format_messages(
        message=customer_message
    )

    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == customer_message


def test_classification_prompt_requires_message_variable() -> None:
    assert CLASSIFICATION_PROMPT.input_variables == ["message"]