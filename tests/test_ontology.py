"""Focused tests for the issue taxonomy and classification result."""

import pytest
from ontology import ClassificationResult, IssueCategory
from pydantic import ValidationError


def test_classification_result_accepts_valid_data() -> None:
    result = ClassificationResult(
        category=IssueCategory.THERMAL,
        intent="thermal.overheating",
        symptoms=["bottom_case_hot", "fan_noise"],
        entities={"model": "MacBook Air M2"},
        confidence=0.92,
        hardware_suspected=True,
    )

    assert result.category is IssueCategory.THERMAL
    assert result.intent == "thermal.overheating"
    assert result.symptoms == ["bottom_case_hot", "fan_noise"]
    assert result.entities == {"model": "MacBook Air M2"}
    assert result.confidence == 0.92
    assert result.hardware_suspected is True


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_classification_result_rejects_out_of_range_confidence(
    confidence: float,
) -> None:
    with pytest.raises(ValidationError):
        ClassificationResult(
            category=IssueCategory.THERMAL,
            intent="thermal.overheating",
            symptoms=["bottom_case_hot"],
            entities={"model": "MacBook Air M2"},
            confidence=confidence,
            hardware_suspected=True,
        )
