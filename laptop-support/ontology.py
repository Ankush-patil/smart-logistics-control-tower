"""Issue taxonomy for the Laptop Support Copilot.

This module contains only the six-category issue taxonomy.
Hardware suspicion is an independent flag, not an issue category.
"""

from enum import Enum

from pydantic import BaseModel, Field


class IssueCategory(str, Enum):
    """Stable machine-readable identifiers for support issue categories."""

    THERMAL = "thermal"
    WIFI_NETWORK = "wifi_network"
    POWER_BATTERY = "power_battery"
    DISPLAY = "display"
    PERFORMANCE_SOFTWARE = "performance_software"
    INPUT_DEVICES = "input_devices"


# Convenience collection for iteration, validation, and future integrations.
ISSUE_CATEGORIES: tuple[IssueCategory, ...] = tuple(IssueCategory)

# This flag is independent of IssueCategory; it must never be added as a
# seventh category.
HARDWARE_SUSPECTED_FLAG = "hardware_suspected"


class ClassificationResult(BaseModel):
    category: IssueCategory
    intent: str
    symptoms: list[str]
    entities: dict[str, str]
    confidence: float = Field(ge=0.0, le=1.0)
    hardware_suspected: bool
