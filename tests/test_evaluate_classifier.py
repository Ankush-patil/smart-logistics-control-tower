"""Offline tests for the classifier evaluation framework."""

import json
from unittest.mock import Mock, call, patch

import pytest
from evaluate_classifier import (
    AccuracyMetrics,
    EvaluationRecord,
    ExtractionEvaluationMetrics,
    ExtractionMetrics,
    build_evaluation_report,
    calculate_accuracy_metrics,
    calculate_entity_metrics,
    calculate_extraction_evaluation_metrics,
    calculate_numeric_summary,
    calculate_symptom_metrics,
    evaluate_dataset,
    evaluate_example,
    safe_divide,
)
from golden_dataset import GOLDEN_DATASET
from httpx import Request, Response
from langchain_core.exceptions import OutputParserException
from langchain_openai.chat_models.base import OpenAIInvalidRequestError
from ontology import ClassificationResult, IssueCategory
from openai import APIConnectionError


def test_evaluate_example_returns_successful_record() -> None:
    example = GOLDEN_DATASET[0]

    prediction = ClassificationResult(
        **example["expected"],
        confidence=0.92,
    )

    fake_chain = Mock()
    fake_chain.invoke.return_value = prediction

    record = evaluate_example(example, fake_chain)

    assert isinstance(record, EvaluationRecord)
    assert record.example_id == example["id"]
    assert record.expected == example["expected"]
    assert record.actual == prediction
    assert record.error is None
    assert record.success is True
    assert record.confidence == 0.92
    assert record.message == example["message"]
    assert record.latency_ms >= 0

    fake_chain.invoke.assert_called_once_with({"message": example["message"]})


def test_evaluate_example_records_expected_failure() -> None:
    example = GOLDEN_DATASET[0]

    fake_chain = Mock()
    fake_chain.invoke.side_effect = OutputParserException(
        "Unable to parse model response."
    )

    record = evaluate_example(example, fake_chain)

    assert record.example_id == example["id"]
    assert record.expected == example["expected"]
    assert record.actual is None
    assert record.error == "OutputParserException"
    assert record.success is False
    assert record.confidence is None
    assert record.latency_ms >= 0

    fake_chain.invoke.assert_called_once_with({"message": example["message"]})


def test_evaluate_example_propagates_unexpected_error() -> None:
    example = GOLDEN_DATASET[0]

    fake_chain = Mock()
    fake_chain.invoke.side_effect = TypeError("Unexpected programming error.")

    with pytest.raises(
        TypeError,
        match="Unexpected programming error",
    ):
        evaluate_example(example, fake_chain)


def test_evaluate_example_calculates_latency() -> None:
    example = GOLDEN_DATASET[0]

    prediction = ClassificationResult(
        **example["expected"],
        confidence=0.92,
    )

    fake_chain = Mock()
    fake_chain.invoke.return_value = prediction

    with patch(
        "evaluate_classifier.perf_counter",
        side_effect=[100.0, 100.25],
    ):
        record = evaluate_example(example, fake_chain)

    assert record.latency_ms == pytest.approx(250.0)


@pytest.mark.parametrize("has_actual", [True, False])
def test_evaluation_record_rejects_invalid_state(
    has_actual: bool,
) -> None:
    example = GOLDEN_DATASET[0]

    actual = (
        ClassificationResult(
            **example["expected"],
            confidence=0.92,
        )
        if has_actual
        else None
    )

    error = "OutputParserException" if has_actual else None

    with pytest.raises(
        ValueError,
        match="Exactly one of actual or error",
    ):
        EvaluationRecord(
            example_id=example["id"],
            expected=example["expected"],
            actual=actual,
            error=error,
            latency_ms=100.0,
        )


def test_evaluation_record_rejects_negative_latency() -> None:
    example = GOLDEN_DATASET[0]

    with pytest.raises(
        ValueError,
        match="Latency cannot be negative",
    ):
        EvaluationRecord(
            example_id=example["id"],
            expected=example["expected"],
            actual=None,
            error="OutputParserException",
            latency_ms=-100.0,
        )


def test_evaluate_dataset_processes_all_examples() -> None:
    predictions = [
        ClassificationResult(
            **example["expected"],
            confidence=0.90,
        )
        for example in GOLDEN_DATASET
    ]

    fake_chain = Mock()
    fake_chain.invoke.side_effect = predictions

    records = evaluate_dataset(
        examples=GOLDEN_DATASET,
        chain=fake_chain,
    )

    assert len(records) == len(GOLDEN_DATASET) == 12
    assert all(record.success for record in records)

    assert [record.example_id for record in records] == [
        example["id"] for example in GOLDEN_DATASET
    ]

    assert [record.actual for record in records] == predictions

    assert fake_chain.invoke.call_count == 12


def test_evaluate_dataset_continues_after_api_error() -> None:
    examples = GOLDEN_DATASET[:3]

    first_prediction = ClassificationResult(
        **examples[0]["expected"],
        confidence=0.90,
    )

    third_prediction = ClassificationResult(
        **examples[2]["expected"],
        confidence=0.85,
    )

    api_error = APIConnectionError(
        request=Request(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions",
        )
    )

    fake_chain = Mock()
    fake_chain.invoke.side_effect = [
        first_prediction,
        api_error,
        third_prediction,
    ]

    records = evaluate_dataset(examples, fake_chain)

    assert len(records) == 3

    assert records[0].success is True
    assert records[0].actual == first_prediction

    assert records[1].success is False
    assert records[1].actual is None
    assert records[1].error == "APIConnectionError"
    assert records[1].confidence is None
    assert records[1].latency_ms >= 0

    assert records[2].success is True
    assert records[2].actual == third_prediction

    assert fake_chain.invoke.call_count == 3


def test_evaluate_dataset_propagates_unexpected_error() -> None:
    examples = GOLDEN_DATASET[:3]

    first_prediction = ClassificationResult(
        **examples[0]["expected"],
        confidence=0.90,
    )

    fake_chain = Mock()
    fake_chain.invoke.side_effect = [
        first_prediction,
        TypeError("Unexpected programming error."),
    ]

    with pytest.raises(
        TypeError,
        match="Unexpected programming error",
    ):
        evaluate_dataset(examples, fake_chain)

    assert fake_chain.invoke.call_count == 2


def test_evaluate_dataset_preserves_invocation_order() -> None:
    examples = GOLDEN_DATASET[:3]

    fake_chain = Mock()
    fake_chain.invoke.side_effect = [
        ClassificationResult(
            **example["expected"],
            confidence=0.90,
        )
        for example in examples
    ]

    evaluate_dataset(examples, fake_chain)

    expected_calls = [call({"message": example["message"]}) for example in examples]

    assert fake_chain.invoke.call_args_list == expected_calls


def test_evaluate_example_records_wrapped_provider_error() -> None:
    example = GOLDEN_DATASET[0]

    request = Request(
        method="POST",
        url="https://api.groq.com/openai/v1/chat/completions",
    )

    error_body = {
        "error": {
            "message": "Invalid response schema.",
            "type": "invalid_request_error",
        }
    }

    response = Response(
        status_code=400,
        request=request,
        json=error_body,
    )

    fake_chain = Mock()

    fake_chain.invoke.side_effect = OpenAIInvalidRequestError(
        "Invalid response schema.",
        response=response,
        body=error_body,
    )

    record = evaluate_example(example, fake_chain)

    assert record.success is False
    assert record.actual is None
    assert record.confidence is None
    assert record.error == "OpenAIInvalidRequestError"
    assert record.latency_ms >= 0

    fake_chain.invoke.assert_called_once_with({"message": example["message"]})


def test_calculate_accuracy_metrics_all_correct() -> None:
    records = [
        EvaluationRecord(
            example_id=example["id"],
            expected=example["expected"],
            actual=ClassificationResult(
                **example["expected"],
                confidence=0.90,
            ),
            error=None,
            latency_ms=100.0,
        )
        for example in GOLDEN_DATASET
    ]

    metrics = calculate_accuracy_metrics(records)

    assert isinstance(metrics, AccuracyMetrics)
    assert metrics.total_examples == 12
    assert metrics.successful_examples == 12
    assert metrics.failed_examples == 0

    assert metrics.category_correct == 12
    assert metrics.intent_correct == 12
    assert metrics.hardware_correct == 12

    assert metrics.execution_success_rate == 1.0
    assert metrics.category_accuracy == 1.0
    assert metrics.intent_accuracy == 1.0
    assert metrics.hardware_accuracy == 1.0


def test_calculate_accuracy_metrics_mixed_results() -> None:
    example = GOLDEN_DATASET[0]
    expected = example["expected"]

    correct_prediction = ClassificationResult(
        **expected,
        confidence=0.90,
    )

    wrong_intent_prediction = correct_prediction.model_copy(
        update={
            "intent": "thermal.cooling_failure",
        }
    )

    wrong_category_prediction = correct_prediction.model_copy(
        update={
            "category": IssueCategory.DISPLAY,
            "intent": "display.physical_damage",
        }
    )

    wrong_hardware_prediction = correct_prediction.model_copy(
        update={
            "hardware_suspected": not expected["hardware_suspected"],
        }
    )

    records = [
        EvaluationRecord(
            example_id="TEST-001",
            expected=expected,
            actual=correct_prediction,
            error=None,
            latency_ms=100.0,
        ),
        EvaluationRecord(
            example_id="TEST-002",
            expected=expected,
            actual=wrong_intent_prediction,
            error=None,
            latency_ms=100.0,
        ),
        EvaluationRecord(
            example_id="TEST-003",
            expected=expected,
            actual=wrong_category_prediction,
            error=None,
            latency_ms=100.0,
        ),
        EvaluationRecord(
            example_id="TEST-004",
            expected=expected,
            actual=None,
            error="APITimeoutError",
            latency_ms=200.0,
        ),
        EvaluationRecord(
            example_id="TEST-005",
            expected=expected,
            actual=wrong_hardware_prediction,
            error=None,
            latency_ms=100.0,
        ),
    ]

    metrics = calculate_accuracy_metrics(records)

    assert metrics.total_examples == 5
    assert metrics.successful_examples == 4
    assert metrics.failed_examples == 1

    assert metrics.category_correct == 3
    assert metrics.intent_correct == 2
    assert metrics.hardware_correct == 3

    assert metrics.execution_success_rate == pytest.approx(0.8)
    assert metrics.category_accuracy == pytest.approx(0.6)
    assert metrics.intent_accuracy == pytest.approx(0.4)
    assert metrics.hardware_accuracy == pytest.approx(0.6)


def test_calculate_accuracy_metrics_all_failed() -> None:
    records = [
        EvaluationRecord(
            example_id=example["id"],
            expected=example["expected"],
            actual=None,
            error="APITimeoutError",
            latency_ms=500.0,
        )
        for example in GOLDEN_DATASET
    ]

    metrics = calculate_accuracy_metrics(records)

    assert metrics.total_examples == 12
    assert metrics.successful_examples == 0
    assert metrics.failed_examples == 12

    assert metrics.execution_success_rate == 0.0
    assert metrics.category_accuracy == 0.0
    assert metrics.intent_accuracy == 0.0
    assert metrics.hardware_accuracy == 0.0


def test_calculate_accuracy_metrics_empty_records() -> None:
    metrics = calculate_accuracy_metrics([])

    assert metrics.total_examples == 0
    assert metrics.successful_examples == 0
    assert metrics.failed_examples == 0

    assert metrics.execution_success_rate == 0.0
    assert metrics.category_accuracy == 0.0
    assert metrics.intent_accuracy == 0.0
    assert metrics.hardware_accuracy == 0.0


@pytest.mark.parametrize(
    ("numerator", "denominator", "expected"),
    [
        (3, 5, 0.6),
        (0, 5, 0.0),
        (5, 5, 1.0),
        (0, 0, 0.0),
    ],
)
def test_safe_divide(
    numerator: int,
    denominator: int,
    expected: float,
) -> None:
    assert safe_divide(
        numerator,
        denominator,
    ) == pytest.approx(expected)


def test_calculate_symptom_metrics_exact_match_and_mismatch() -> None:
    example = GOLDEN_DATASET[0]
    actual = ClassificationResult(
        **{
            **example["expected"],
            "symptoms": [
                example["expected"]["symptoms"][0],
                "fan_grinding_noise",
            ],
        },
        confidence=0.8,
    )
    record = EvaluationRecord(
        example_id=example["id"],
        expected=example["expected"],
        actual=actual,
        error=None,
        latency_ms=100.0,
    )

    metrics = calculate_symptom_metrics([record])

    assert metrics == ExtractionMetrics(
        true_positives=1,
        false_positives=1,
        false_negatives=1,
    )
    assert metrics.precision == pytest.approx(0.5)
    assert metrics.recall == pytest.approx(0.5)
    assert metrics.f1_score == pytest.approx(0.5)


def test_calculate_entity_metrics_requires_exact_key_value_match() -> None:
    example = GOLDEN_DATASET[0]
    actual = ClassificationResult(
        **{
            **example["expected"],
            "entities": {
                "model": "MacBook Air M2",
                "activity": "video editing",
                "application": "Final Cut Pro",
            },
        },
        confidence=0.8,
    )
    record = EvaluationRecord(
        example_id=example["id"],
        expected=example["expected"],
        actual=actual,
        error=None,
        latency_ms=100.0,
    )

    metrics = calculate_entity_metrics([record])

    assert metrics.true_positives == 1
    assert metrics.false_positives == 2
    assert metrics.false_negatives == 1
    assert metrics.precision == pytest.approx(1 / 3)
    assert metrics.recall == pytest.approx(0.5)
    assert metrics.f1_score == pytest.approx(0.4)


def test_extraction_metrics_count_failed_examples_as_false_negatives() -> None:
    successful_example = GOLDEN_DATASET[0]
    failed_example = GOLDEN_DATASET[1]

    successful_record = EvaluationRecord(
        example_id=successful_example["id"],
        expected=successful_example["expected"],
        actual=ClassificationResult(
            **successful_example["expected"],
            confidence=0.9,
        ),
        error=None,
        latency_ms=100.0,
    )
    failed_record = EvaluationRecord(
        example_id=failed_example["id"],
        expected=failed_example["expected"],
        actual=None,
        error="APIError",
        latency_ms=200.0,
    )

    metrics = calculate_extraction_evaluation_metrics(
        [successful_record, failed_record]
    )

    assert isinstance(metrics, ExtractionEvaluationMetrics)
    assert metrics.symptoms.true_positives == len(
        successful_example["expected"]["symptoms"]
    )
    assert metrics.symptoms.false_negatives == len(
        failed_example["expected"]["symptoms"]
    )
    assert metrics.entities.true_positives == len(
        successful_example["expected"]["entities"]
    )
    assert metrics.entities.false_negatives == len(
        failed_example["expected"]["entities"]
    )


def test_calculate_numeric_summary_handles_values_and_empty_input() -> None:
    summary = calculate_numeric_summary([1.0, 2.0, 6.0])

    assert summary.count == 3
    assert summary.mean == pytest.approx(3.0)
    assert summary.median == pytest.approx(2.0)
    assert summary.minimum == 1.0
    assert summary.maximum == 6.0

    empty_summary = calculate_numeric_summary([])

    assert empty_summary.count == 0
    assert empty_summary.mean is None
    assert empty_summary.median is None
    assert empty_summary.minimum is None
    assert empty_summary.maximum is None


def test_build_evaluation_report_is_json_serializable_and_detailed() -> None:
    successful_example = GOLDEN_DATASET[0]
    failed_example = GOLDEN_DATASET[1]
    records = [
        EvaluationRecord(
            example_id=successful_example["id"],
            expected=successful_example["expected"],
            actual=ClassificationResult(
                **successful_example["expected"],
                confidence=0.9,
            ),
            error=None,
            latency_ms=100.0,
            message=successful_example["message"],
        ),
        EvaluationRecord(
            example_id=failed_example["id"],
            expected=failed_example["expected"],
            actual=None,
            error="APIError",
            latency_ms=200.0,
            message=failed_example["message"],
        ),
    ]

    report = build_evaluation_report(records)
    serialized_report = json.dumps(report)

    assert serialized_report
    assert report["summary"]["accuracy"]["total_examples"] == 2
    assert report["summary"]["accuracy"]["successful_examples"] == 1
    assert report["summary"]["accuracy"]["failed_examples"] == 1
    assert report["summary"]["confidence"]["mean"] == pytest.approx(0.9)
    assert report["summary"]["latency_ms"]["mean"] == pytest.approx(150.0)
    assert report["summary"]["errors"] == {
        "count": 1,
        "by_type": {"APIError": 1},
    }
    assert len(report["records"]) == 2
    assert report["records"][0]["message"] == successful_example["message"]
    assert report["records"][0]["expected"]["category"] == (
        successful_example["expected"]["category"].value
    )
    assert report["records"][1]["actual"] is None
