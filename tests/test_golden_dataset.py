"""Validate the integrity of the golden classification dataset."""

from collections import Counter
from unittest.mock import patch

import pytest
from agents.conversational import create_chat_model
from golden_dataset import GOLDEN_DATASET
from ontology import IssueCategory


def test_golden_dataset_has_twelve_unique_examples() -> None:
    assert len(GOLDEN_DATASET) == 12
    ids = [example["id"] for example in GOLDEN_DATASET]
    assert len(set(ids)) == 12


def test_each_category_appears_exactly_twice() -> None:
    actual = Counter(example["expected"]["category"] for example in GOLDEN_DATASET)
    expected = Counter({category: 2 for category in IssueCategory})
    assert actual == expected


def test_every_expected_result_contains_required_fields() -> None:
    required_fields = {
        "category",
        "intent",
        "symptoms",
        "entities",
        "hardware_suspected",
    }
    for example in GOLDEN_DATASET:
        missing = required_fields - example["expected"].keys()
        assert not missing, f"{example['id']}: missing fields {missing}"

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
    monkeypatch.setenv(
        "GROQ_API_KEY",
        "test-groq-api-key",
    )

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