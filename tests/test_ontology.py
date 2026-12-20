"""Focused tests for the issue taxonomy and classification result."""

import pytest
from ontology import (
    HARDWARE_SUSPECTED_FLAG,
    ISSUE_CATEGORIES,
    ClassificationResult,
    IssueCategory,
)
from pydantic import ValidationError


def test_classification_result_accepts_valid_data() -> None:
    result = ClassificationResult(
        category=IssueCategory.THERMAL,
        intent="thermal.overheating",
        symptoms=["overheating_at_idle", "fan_grinding_noise"],
        entities={"model": "MacBook Air M2"},
        confidence=0.92,
        hardware_suspected=True,
    )

    assert result.category is IssueCategory.THERMAL
    assert result.intent == "thermal.overheating"
    assert result.symptoms == ["overheating_at_idle", "fan_grinding_noise"]
    assert result.entities.model == "MacBook Air M2"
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
            symptoms=["overheating_at_idle"],
            entities={"model": "MacBook Air M2"},
            confidence=confidence,
            hardware_suspected=True,
        )


def test_issue_categories_contains_exactly_six_expected_categories() -> None:
    expected = {
        "thermal",
        "wifi_network",
        "power_battery",
        "display",
        "performance_software",
        "input_devices",
    }

    assert len(ISSUE_CATEGORIES) == 6
    assert {category.value for category in ISSUE_CATEGORIES} == expected
    assert set(ISSUE_CATEGORIES) == set(IssueCategory)


@pytest.mark.parametrize("hardware_suspected", [True, False])
def test_hardware_suspicion_is_independent(
    hardware_suspected: bool,
) -> None:
    assert HARDWARE_SUSPECTED_FLAG == "hardware_suspected"
    assert HARDWARE_SUSPECTED_FLAG not in {category.value for category in IssueCategory}

    result = ClassificationResult(
        category=IssueCategory.THERMAL,
        intent="thermal.overheating",
        symptoms=["overheating_at_idle"],
        entities={"model": "MacBook Air M2"},
        confidence=0.92,
        hardware_suspected=hardware_suspected,
    )

    assert result.category is IssueCategory.THERMAL
    assert result.hardware_suspected is hardware_suspected


def test_classification_result_rejects_unknown_category() -> None:
    with pytest.raises(ValidationError) as exc_info:
        ClassificationResult.model_validate(
            {
                "category": "hardware",
                "intent": "thermal.overheating",
                "symptoms": ["overheating_at_idle"],
                "entities": {"model": "MacBook Air M2"},
                "confidence": 0.92,
                "hardware_suspected": True,
            }
        )

    assert exc_info.value.errors()[0]["loc"] == ("category",)
    assert exc_info.value.errors()[0]["type"] == "enum"
