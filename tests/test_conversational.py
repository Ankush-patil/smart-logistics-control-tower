"""Tests for the conversational agent."""

from unittest.mock import Mock

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompt_values import ChatPromptValue
from langchain_core.runnables import RunnableLambda

from conversational import (
    CLASSIFICATION_PROMPT,
    build_classification_chain,
)
from ontology import ClassificationResult, IssueCategory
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


def test_classification_chain_returns_structured_result() -> None:
    customer_message = (
        "My MacBook Air M2 gets very hot during video export."
    )

    expected = ClassificationResult(
        category=IssueCategory.THERMAL,
        intent="thermal.overheating",
        symptoms=["overheating_during_video_export"],
        entities={
            "model": "MacBook Air M2",
            "activity": "video export",
        },
        confidence=0.92,
        hardware_suspected=False,
    )

    def fake_response(
        prompt: ChatPromptValue,
    ) -> ClassificationResult:
        messages = prompt.to_messages()

        assert len(messages) == 2
        assert isinstance(messages[0], SystemMessage)
        assert isinstance(messages[1], HumanMessage)
        assert messages[0].content == CLASSIFICATION_SYSTEM_PROMPT
        assert messages[1].content == customer_message

        return expected

    fake_model = Mock(spec=BaseChatModel)

    fake_model.with_structured_output.return_value = (
        RunnableLambda(fake_response)
    )

    chain = build_classification_chain(fake_model)

    result = chain.invoke({"message": customer_message})

    assert isinstance(result, ClassificationResult)
    assert result == expected

    fake_model.with_structured_output.assert_called_once_with(
        ClassificationResult
    )