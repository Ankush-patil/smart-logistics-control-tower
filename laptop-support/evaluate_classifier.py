"""Evaluation framework for the conversational agent."""

import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import mean, median
from time import perf_counter

from agents.conversational import (
    build_classification_chain,
    classify_issue,
    create_chat_model,
)
from golden_dataset import GOLDEN_DATASET, ExpectedClassification, GoldenExample

# from unseen_dataset import UNSEEN_DATASET as GOLDEN_DATASET
from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable
from langchain_openai.chat_models.base import OpenAIInvalidRequestError
from ontology import ClassificationResult
from openai import APIError
from pydantic import ValidationError


@dataclass(frozen=True)
class EvaluationRecord:
    """Result of evaluating one golden dataset example."""

    example_id: str
    expected: ExpectedClassification
    actual: ClassificationResult | None
    error: str | None
    latency_ms: float
    message: str | None = None

    def __post_init__(self) -> None:
        """Ensure the evaluation record is internally consistent."""

        if (self.actual is None) == (self.error is None):
            raise ValueError("Exactly one of actual or error must be provided.")

        if self.latency_ms < 0:
            raise ValueError("Latency cannot be negative.")

    @property
    def success(self) -> bool:
        """Return whether classification execution succeeded."""

        return self.actual is not None

    @property
    def confidence(self) -> float | None:
        """Return model confidence when a prediction exists."""

        if self.actual is None:
            return None

        return self.actual.confidence


def evaluate_example(
    example: GoldenExample,
    chain: Runnable[dict[str, str], ClassificationResult],
) -> EvaluationRecord:
    """Evaluate one golden example using the supplied chain."""

    start_time = perf_counter()

    actual: ClassificationResult | None = None
    error: str | None = None

    try:
        actual = classify_issue(
            message=example["message"],
            chain=chain,
        )

    except (
        APIError,
        OutputParserException,
        OpenAIInvalidRequestError,
        ValidationError,
    ) as exc:
        error = type(exc).__name__

    latency_ms = (perf_counter() - start_time) * 1000

    return EvaluationRecord(
        example_id=example["id"],
        expected=example["expected"],
        actual=actual,
        error=error,
        latency_ms=latency_ms,
        message=example["message"],
    )


def evaluate_dataset(
    examples: Sequence[GoldenExample],
    chain: Runnable[dict[str, str], ClassificationResult],
) -> list[EvaluationRecord]:
    """Evaluate a collection of examples using one classification chain."""

    records: list[EvaluationRecord] = []

    for example in examples:
        record = evaluate_example(
            example=example,
            chain=chain,
        )

        records.append(record)

    return records


@dataclass(frozen=True)
class AccuracyMetrics:
    """Aggregate exact-match classification metrics."""

    total_examples: int
    successful_examples: int
    category_correct: int
    intent_correct: int
    hardware_correct: int

    @property
    def failed_examples(self) -> int:
        return self.total_examples - self.successful_examples

    @property
    def execution_success_rate(self) -> float:
        return safe_divide(
            self.successful_examples,
            self.total_examples,
        )

    @property
    def category_accuracy(self) -> float:
        return safe_divide(
            self.category_correct,
            self.total_examples,
        )

    @property
    def intent_accuracy(self) -> float:
        return safe_divide(
            self.intent_correct,
            self.total_examples,
        )

    @property
    def hardware_accuracy(self) -> float:
        return safe_divide(
            self.hardware_correct,
            self.total_examples,
        )


def safe_divide(
    numerator: int,
    denominator: int,
) -> float:
    """Return a ratio, or zero when the denominator is zero."""

    if denominator == 0:
        return 0.0

    return numerator / denominator


def calculate_accuracy_metrics(
    records: Sequence[EvaluationRecord],
) -> AccuracyMetrics:
    """Calculate exact-match metrics across all examples."""

    successful_examples = 0
    category_correct = 0
    intent_correct = 0
    hardware_correct = 0

    for record in records:
        actual = record.actual

        if actual is None:
            continue

        successful_examples += 1

        expected = record.expected

        if actual.category == expected["category"]:
            category_correct += 1

        if actual.intent == expected["intent"]:
            intent_correct += 1

        if actual.hardware_suspected == expected["hardware_suspected"]:
            hardware_correct += 1

    return AccuracyMetrics(
        total_examples=len(records),
        successful_examples=successful_examples,
        category_correct=category_correct,
        intent_correct=intent_correct,
        hardware_correct=hardware_correct,
    )


@dataclass(frozen=True)
class ExtractionMetrics:
    """Micro-averaged extraction metrics."""

    true_positives: int
    false_positives: int
    false_negatives: int

    @property
    def precision(self) -> float:
        return safe_divide(
            self.true_positives,
            self.true_positives + self.false_positives,
        )

    @property
    def recall(self) -> float:
        return safe_divide(
            self.true_positives,
            self.true_positives + self.false_negatives,
        )

    @property
    def f1_score(self) -> float:
        return safe_divide(
            2 * self.true_positives,
            2 * self.true_positives + self.false_positives + self.false_negatives,
        )


@dataclass(frozen=True)
class ExtractionEvaluationMetrics:
    """Aggregate metrics for multi-value classification fields."""

    symptoms: ExtractionMetrics
    entities: ExtractionMetrics


def calculate_set_metrics[T](
    expected: set[T],
    actual: set[T],
) -> ExtractionMetrics:
    """Calculate exact-match counts between two sets."""

    return ExtractionMetrics(
        true_positives=len(expected & actual),
        false_positives=len(actual - expected),
        false_negatives=len(expected - actual),
    )


def calculate_symptom_metrics(
    records: Sequence[EvaluationRecord],
) -> ExtractionMetrics:
    """Calculate micro-averaged symptom extraction metrics."""

    true_positives = 0
    false_positives = 0
    false_negatives = 0

    for record in records:
        expected = set(record.expected["symptoms"])

        actual = set(record.actual.symptoms) if record.actual is not None else set()

        metrics = calculate_set_metrics(
            expected=expected,
            actual=actual,
        )

        true_positives += metrics.true_positives
        false_positives += metrics.false_positives
        false_negatives += metrics.false_negatives

    return ExtractionMetrics(
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
    )


def calculate_entity_metrics(
    records: Sequence[EvaluationRecord],
) -> ExtractionMetrics:
    """Calculate micro-averaged entity metrics using exact key-value matches."""

    true_positives = 0
    false_positives = 0
    false_negatives = 0

    for record in records:
        expected = set(record.expected["entities"].items())
        actual = (
            set(record.actual.entities.model_dump(exclude_none=True).items())
            if record.actual is not None
            else set()
        )

        metrics = calculate_set_metrics(
            expected=expected,
            actual=actual,
        )

        true_positives += metrics.true_positives
        false_positives += metrics.false_positives
        false_negatives += metrics.false_negatives

    return ExtractionMetrics(
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
    )


def calculate_extraction_evaluation_metrics(
    records: Sequence[EvaluationRecord],
) -> ExtractionEvaluationMetrics:
    """Calculate symptom and entity extraction metrics."""

    return ExtractionEvaluationMetrics(
        symptoms=calculate_symptom_metrics(records),
        entities=calculate_entity_metrics(records),
    )


@dataclass(frozen=True)
class NumericSummary:
    """Summary statistics for a sequence of numeric observations."""

    count: int
    mean: float | None
    median: float | None
    minimum: float | None
    maximum: float | None


def calculate_numeric_summary(
    values: Sequence[float],
) -> NumericSummary:
    """Calculate count, mean, median, minimum, and maximum."""

    if not values:
        return NumericSummary(
            count=0,
            mean=None,
            median=None,
            minimum=None,
            maximum=None,
        )

    return NumericSummary(
        count=len(values),
        mean=mean(values),
        median=median(values),
        minimum=min(values),
        maximum=max(values),
    )


def _extraction_metrics_report(metrics: ExtractionMetrics) -> dict[str, int | float]:
    return {
        "true_positives": metrics.true_positives,
        "false_positives": metrics.false_positives,
        "false_negatives": metrics.false_negatives,
        "precision": metrics.precision,
        "recall": metrics.recall,
        "f1_score": metrics.f1_score,
    }


def _numeric_summary_report(summary: NumericSummary) -> dict[str, int | float | None]:
    return {
        "count": summary.count,
        "mean": summary.mean,
        "median": summary.median,
        "minimum": summary.minimum,
        "maximum": summary.maximum,
    }


def build_evaluation_report(
    records: Sequence[EvaluationRecord],
) -> dict[str, object]:
    """Build a JSON-serializable report from evaluation records."""

    accuracy = calculate_accuracy_metrics(records)
    extraction = calculate_extraction_evaluation_metrics(records)
    confidences = [
        record.confidence for record in records if record.confidence is not None
    ]
    latencies = [record.latency_ms for record in records]
    errors = Counter(record.error for record in records if record.error is not None)

    return {
        "summary": {
            "accuracy": {
                "total_examples": accuracy.total_examples,
                "successful_examples": accuracy.successful_examples,
                "failed_examples": accuracy.failed_examples,
                "execution_success_rate": accuracy.execution_success_rate,
                "category_accuracy": accuracy.category_accuracy,
                "intent_accuracy": accuracy.intent_accuracy,
                "hardware_accuracy": accuracy.hardware_accuracy,
            },
            "extraction": {
                "symptoms": _extraction_metrics_report(extraction.symptoms),
                "entities": _extraction_metrics_report(extraction.entities),
            },
            "confidence": _numeric_summary_report(
                calculate_numeric_summary(confidences)
            ),
            "latency_ms": _numeric_summary_report(calculate_numeric_summary(latencies)),
            "errors": {
                "count": sum(errors.values()),
                "by_type": dict(sorted(errors.items())),
            },
        },
        "records": [
            {
                "example_id": record.example_id,
                "message": record.message,
                "expected": {
                    **record.expected,
                    "category": record.expected["category"].value,
                },
                "actual": (
                    record.actual.model_dump(mode="json")
                    if record.actual is not None
                    else None
                ),
                "confidence": record.confidence,
                "latency_ms": record.latency_ms,
                "error": record.error,
            }
            for record in records
        ],
    }


def main() -> None:
    """Run the baseline evaluation against all golden examples."""

    model = create_chat_model()
    chain = build_classification_chain(model)
    records = evaluate_dataset(GOLDEN_DATASET, chain)
    report = build_evaluation_report(records)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
