from pathlib import Path
import sys


PROJECT_MODULE_DIR = Path(__file__).resolve().parents[1] / "laptop-support"
sys.path.insert(0, str(PROJECT_MODULE_DIR))

from ontology import HARDWARE_SUSPECTED_FLAG, IssueCategory, ISSUE_CATEGORIES


def test_issue_categories() -> None:
    assert ISSUE_CATEGORIES == (
        IssueCategory.THERMAL,
        IssueCategory.WIFI_NETWORK,
        IssueCategory.POWER_BATTERY,
        IssueCategory.DISPLAY,
        IssueCategory.PERFORMANCE_SOFTWARE,
        IssueCategory.INPUT_DEVICES,
    )


def test_hardware_suspected_is_independent_flag() -> None:
    assert HARDWARE_SUSPECTED_FLAG == "hardware_suspected"
    assert HARDWARE_SUSPECTED_FLAG not in ISSUE_CATEGORIES
