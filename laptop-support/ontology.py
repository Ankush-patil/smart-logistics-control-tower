"""Issue taxonomy for the Laptop Support Copilot.

This module contains only the six-category issue taxonomy.
Hardware suspicion is an independent flag, not an issue category.
"""

from enum import Enum

from pydantic import BaseModel, Field
from pydantic import ConfigDict
from pydantic import model_validator

from enum import Enum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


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


# class ClassificationResult(BaseModel):
#     category: IssueCategory
#     intent: str
#     symptoms: list[str]
#     entities: dict[str, str]
#     confidence: float = Field(ge=0.0, le=1.0)
#     hardware_suspected: bool

class IntentType(str, Enum):
    OVERHEATING = "thermal.overheating"
    COOLING_FAILURE = "thermal.cooling_failure"

    INTERMITTENT_CONNECTION = "wifi_network.intermittent_connection"
    ADAPTER_FAILURE = "wifi_network.adapter_failure"

    RAPID_DRAIN = "power_battery.rapid_drain"
    BATTERY_SWELLING = "power_battery.battery_swelling"

    RESOLUTION_ISSUE = "display.resolution_issue"
    PHYSICAL_DAMAGE = "display.physical_damage"

    SLOW_PERFORMANCE = "performance_software.slow_performance"
    STORAGE_FAILURE = "performance_software.storage_failure"

    KEYBOARD_LAYOUT = "input_devices.keyboard_layout"
    KEYBOARD_FAILURE = "input_devices.keyboard_failure"



class ExtractedEntities(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str | None = None
    application: str | None = None
    activity: str | None = None
    network: str | None = None
    event: str | None = None
    component: str | None = None
    tab_count: str | None = None
    diagnostic_tool: str | None = None
    keyboard_layout: str | None = None



class SymptomType(str, Enum):
    OVERHEATING_DURING_VIDEO_EXPORT = "overheating_during_video_export"
    COOLS_AFTER_WORKLOAD = "cools_after_workload"
    OVERHEATING_AT_IDLE = "overheating_at_idle"
    FAN_GRINDING_NOISE = "fan_grinding_noise"

    INTERMITTENT_WIFI_DISCONNECTS = "intermittent_wifi_disconnects"
    OFFICE_WIFI_WORKS = "office_wifi_works"
    WIFI_HARDWARE_NOT_DETECTED = "wifi_hardware_not_detected"
    ISSUE_PERSISTS_AFTER_RESTART = "issue_persists_after_restart"

    RAPID_BATTERY_DRAIN_DURING_CALLS = "rapid_battery_drain_during_calls"
    BOTTOM_CASE_BULGING = "bottom_case_bulging"
    LAPTOP_NOT_SITTING_FLAT = "laptop_not_sitting_flat"

    TEXT_TOO_SMALL_AFTER_RESOLUTION_CHANGE = "text_too_small_after_resolution_change"
    CRACKED_SCREEN = "cracked_screen"
    VERTICAL_COLORED_LINES = "vertical_colored_lines"

    SLOW_PERFORMANCE_WITH_MANY_TABS = "slow_performance_with_many_tabs"
    PERFORMANCE_RECOVERS_AFTER_CLOSING_TABS = "performance_recovers_after_closing_tabs"
    SYSTEM_FREEZING = "system_freezing"
    STORAGE_HARDWARE_FAULT_REPORTED = "storage_hardware_fault_reported"

    INCORRECT_SYMBOLS_AFTER_LAYOUT_CHANGE = "incorrect_symbols_after_layout_change"
    UNRESPONSIVE_KEYBOARD_KEYS = "unresponsive_keyboard_keys"

    OTHER = "other"

class ClassificationResult(BaseModel):
    category: IssueCategory
    intent: IntentType
    symptoms: list[SymptomType]
    entities: ExtractedEntities
    confidence: float = Field(ge=0.0, le=1.0)
    hardware_suspected: bool

    @model_validator(mode="after")
    def validate_intent_category(self):
        if not self.intent.value.startswith(
            self.category.value + "."
        ):
            raise ValueError("Intent must belong to category")

        return self