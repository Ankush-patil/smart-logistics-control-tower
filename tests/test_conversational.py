"""Tests for the conversational agent."""

from unittest.mock import Mock, patch

import pytest
from agents.conversational import (
    CLASSIFICATION_PROMPT,
    build_classification_chain,
    classify_issue,
    create_chat_model,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompt_values import ChatPromptValue
from langchain_core.runnables import RunnableLambda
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
    customer_message = "My MacBook Air M2 gets very hot during video export."

    messages = CLASSIFICATION_PROMPT.format_messages(message=customer_message)

    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == customer_message


def test_classification_prompt_requires_message_variable() -> None:
    assert CLASSIFICATION_PROMPT.input_variables == ["message"]


def test_classification_chain_returns_structured_result() -> None:
    customer_message = "My MacBook Air M2 gets very hot during video export."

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

    fake_model.with_structured_output.return_value = RunnableLambda(fake_response)

    chain = build_classification_chain(fake_model)

    result = chain.invoke({"message": customer_message})

    assert isinstance(result, ClassificationResult)
    assert result == expected

    fake_model.with_structured_output.assert_called_once_with(
        ClassificationResult,
        method="function_calling",
        strict=False,
    )


@pytest.mark.parametrize("api_key", [None, "", "   "])
def test_create_chat_model_rejects_missing_api_key(
    monkeypatch: pytest.MonkeyPatch,
    api_key: str | None,
) -> None:
    if api_key is None:
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
    else:
        monkeypatch.setenv("GROQ_API_KEY", api_key)

    with patch("agents.conversational.ChatOpenAI") as mock_client:
        with pytest.raises(
            ValueError,
            match="GROQ_API_KEY environment variable is required",
        ):
            create_chat_model()

        mock_client.assert_not_called()


def test_create_chat_model_uses_groq_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-api-key")

    with patch("agents.conversational.ChatOpenAI") as mock_client:
        model = create_chat_model()

        mock_client.assert_called_once_with(
            model="openai/gpt-oss-120b",
            api_key="test-groq-api-key",
            base_url="https://api.groq.com/openai/v1",
            temperature=0.0,
            timeout=30.0,
            max_retries=2,
        )

        assert model is mock_client.return_value


def test_classify_issue_returns_classification_result() -> None:
    expected = ClassificationResult(
        category=IssueCategory.THERMAL,
        intent="thermal.overheating",
        symptoms=["overheating_during_video_export"],
        entities={"model": "MacBook Air M2"},
        confidence=0.92,
        hardware_suspected=False,
    )

    fake_chain = Mock()
    fake_chain.invoke.return_value = expected

    message = "My MacBook Air M2 is overheating."

    result = classify_issue(message, fake_chain)

    assert isinstance(result, ClassificationResult)
    assert result == expected

    fake_chain.invoke.assert_called_once_with({"message": message})


@pytest.mark.parametrize("message", ["", " ", "\n", "\t"])
def test_classify_issue_rejects_empty_message(
    message: str,
) -> None:
    fake_chain = Mock()

    with pytest.raises(
        ValueError,
        match="Customer message must not be empty",
    ):
        classify_issue(message, fake_chain)

    fake_chain.invoke.assert_not_called()
