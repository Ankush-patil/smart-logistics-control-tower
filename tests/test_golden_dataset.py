"""Validate the integrity of the golden classification dataset."""

from collections import Counter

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
