"""Issue taxonomy and slot schemas for the Laptop Support Copilot.

Contains the six-category issue taxonomy, the classification result and the
Dialog Manager slot schemas. Hardware suspicion is an independent flag, not an
issue category.
"""

from enum import Enum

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


# ---------------------------------------------------------------------------
# Slot schemas for the Dialog Manager (LSC-009)
# ---------------------------------------------------------------------------


class SlotSpec(BaseModel):
    """Definition of one slot: what it means and how to ask for it."""

    name: str
    description: str
    question: str  # fallback wording when the LLM is unavailable
    required: bool = True
    # ClassificationResult.entities keys that can fill this slot.
    entity_aliases: tuple[str, ...] = ()


_MODEL = SlotSpec(
    name="model",
    description="Laptop make and model, e.g. MacBook Air M2 or Dell Latitude 5440",
    question="Which laptop model is it?",
    entity_aliases=("model", "device_model", "laptop_model", "device"),
)
_OS_VERSION = SlotSpec(
    name="os_version",
    description="Operating system and version, e.g. macOS 15.1 or Windows 11 24H2",
    question="Which operating system version are you on?",
    entity_aliases=(
        "os_version",
        "operating_system",
        "os",
        "macos_version",
        "windows_version",
    ),
)
_ERROR_TEXT = SlotSpec(
    name="error_text",
    description="Exact error message or code shown, if any",
    question="Do you see any error message or code? If so, what does it say?",
    entity_aliases=("error_text", "error", "error_message", "error_code"),
)

# Slots per category, in priority order (most useful question first).
SLOT_SCHEMAS: dict[IssueCategory, tuple[SlotSpec, ...]] = {
    IssueCategory.THERMAL: (
        SlotSpec(
            name="when",
            description="When it gets hot: idle, under load (which apps), or while charging",
            question="Does it get hot mostly when idle, while charging, or when running heavy apps?",
            entity_aliases=("when", "activity", "trigger"),
        ),
        _MODEL,
        SlotSpec(
            name="recent_change",
            description="Anything that changed before it started: OS update, new app, drop, new charger",
            question="Did anything change around when this started, like an update or a new app?",
            entity_aliases=("recent_change", "recent_update", "update"),
        ),
        SlotSpec(
            name="fan_noise",
            description="Whether the fan is loud, silent, grinding or clicking",
            question="Is the fan loud, silent, or making a grinding or clicking noise?",
            required=False,
            entity_aliases=("fan_noise", "fan", "noise"),
        ),
        SlotSpec(
            name="surface",
            description="What the laptop is used on: desk, bed, lap, cushion",
            question="What surface is the laptop usually on, like a desk, bed or lap?",
            required=False,
            entity_aliases=("surface",),
        ),
    ),
    IssueCategory.WIFI_NETWORK: (
        SlotSpec(
            name="toggle_state",
            description="Wi-Fi switch state: greyed out, on but not connecting, or connected but dropping",
            question="Is the Wi-Fi switch greyed out, on but not connecting, or connected but dropping?",
            entity_aliases=("toggle_state", "wifi_state"),
        ),
        SlotSpec(
            name="other_devices_ok",
            description="Whether other devices work fine on the same network",
            question="Do other devices, like your phone, work fine on the same Wi-Fi?",
            entity_aliases=("other_devices_ok", "other_devices"),
        ),
        SlotSpec(
            name="recent_update",
            description="Recent OS or driver update, or new VPN / security software",
            question="Did this start after an update, a driver change, or installing a VPN?",
            entity_aliases=("recent_update", "recent_change", "update"),
        ),
        _ERROR_TEXT.model_copy(update={"required": False}),
    ),
    IssueCategory.POWER_BATTERY: (
        SlotSpec(
            name="charger_type",
            description="Charger used: original or third-party, wattage, MagSafe or USB-C",
            question="Which charger are you using: the original one or a third-party one, and is it USB-C or MagSafe?",
            entity_aliases=("charger_type", "charger"),
        ),
        SlotSpec(
            name="charge_light",
            description="Whether the charging light / MagSafe LED turns on, and its colour",
            question="When you plug it in, does the charging light come on? What colour is it?",
            entity_aliases=("charge_light", "magsafe_light", "led"),
        ),
        SlotSpec(
            name="when_started",
            description="When the problem started and whether it happens every time",
            question="When did this start, and does it happen every time?",
            entity_aliases=("when_started", "onset", "since"),
        ),
        SlotSpec(
            name="battery_health",
            description="Battery health percentage or status shown in settings",
            question="What battery health percentage or status does your battery settings page show?",
            required=False,
            entity_aliases=("battery_health",),
        ),
    ),
    IssueCategory.DISPLAY: (
        SlotSpec(
            name="external_monitor_works",
            description="Whether an external monitor shows a normal picture",
            question="If you connect an external monitor, does the picture look normal there?",
            entity_aliases=("external_monitor_works", "external_monitor"),
        ),
        SlotSpec(
            name="drop_or_liquid",
            description="Whether the laptop was dropped, pressed or exposed to liquid",
            question="Has the laptop been dropped, pressed, or exposed to any liquid recently?",
            entity_aliases=("drop_or_liquid", "damage"),
        ),
        SlotSpec(
            name="when",
            description="When the display issue appears: always, at low brightness, at a lid angle, after sleep",
            question="When does it happen: all the time, at certain brightness levels, or when you move the lid?",
            entity_aliases=("when", "trigger"),
        ),
        _MODEL.model_copy(update={"required": False}),
    ),
    IssueCategory.PERFORMANCE_SOFTWARE: (
        SlotSpec(
            name="which_app",
            description="Which app or task is slow, crashing or failing",
            question="Which app or task is slow or crashing?",
            entity_aliases=("which_app", "application", "app", "software"),
        ),
        _ERROR_TEXT,
        _OS_VERSION,
        SlotSpec(
            name="free_storage",
            description="Free disk space available",
            question="Roughly how much free storage space do you have?",
            required=False,
            entity_aliases=("free_storage", "storage"),
        ),
    ),
    IssueCategory.INPUT_DEVICES: (
        SlotSpec(
            name="which_keys",
            description="Which keys, trackpad areas or gestures are affected",
            question="Which keys or trackpad gestures are affected?",
            entity_aliases=("which_keys", "keys", "component", "input_device"),
        ),
        SlotSpec(
            name="liquid_spill",
            description="Whether anything was spilled on the keyboard or trackpad",
            question="Has anything been spilled on the keyboard or trackpad?",
            entity_aliases=("liquid_spill", "spill"),
        ),
        SlotSpec(
            name="external_keyboard_works",
            description="Whether an external keyboard or mouse works normally",
            question="Does an external keyboard or mouse work normally?",
            entity_aliases=("external_keyboard_works", "external_keyboard"),
        ),
    ),
}

# Hardware route: replaces the category schema when hardware_suspected is true.
DISPATCH_SLOT_SCHEMA: tuple[SlotSpec, ...] = (
    SlotSpec(
        name="serial",
        description="Device serial number or service tag (used for the warranty check)",
        question="Could you share the serial number? It's on the bottom of the case or in the system settings.",
        entity_aliases=("serial", "serial_number", "service_tag"),
    ),
    SlotSpec(
        name="damage_type",
        description="What happened: liquid spill, drop, cracked screen, swollen battery, no power",
        question="What happened to the laptop, for example a spill, a drop, or it just stopped powering on?",
        entity_aliases=("damage_type", "damage", "cause"),
    ),
    SlotSpec(
        name="pincode",
        description="6-digit Indian postal pincode where service is needed",
        question="What's your pincode?",
    ),
    SlotSpec(
        name="service_mode",
        description="Preferred service mode: onsite, carry-in or mail-in",
        question="Would you prefer a technician visit, dropping it at a service centre, or mailing it in?",
    ),
    SlotSpec(
        name="preferred_slot",
        description="Preferred day or time for the technician visit",
        question="Which day or time suits you for the technician visit?",
        required=False,
    ),
)

# Used when the category is not known yet (classification failed or ambiguous).
GENERIC_SLOT_SCHEMA: tuple[SlotSpec, ...] = (
    SlotSpec(
        name="symptom_details",
        description="What exactly the customer sees or experiences",
        question="Could you describe what exactly happens, and when you first noticed it?",
    ),
    _MODEL,
)


def slot_schema_for(
    category: IssueCategory | str | None, hardware_suspected: bool
) -> tuple[SlotSpec, ...]:
    """Return the slot schema the Dialog Manager should fill."""
    if hardware_suspected:
        return DISPATCH_SLOT_SCHEMA
    try:
        return SLOT_SCHEMAS[IssueCategory(category)]
    except ValueError:
        return GENERIC_SLOT_SCHEMA


# ---------------------------------------------------------------------------
# Dialog Manager structured output (LSC-009)
# ---------------------------------------------------------------------------


class SlotUpdate(BaseModel):
    name: str
    value: str


class DialogDecision(BaseModel):
    filled_slots: list[SlotUpdate] = Field(default_factory=list)
    question: str | None = None
    asked_slots: list[str] = Field(default_factory=list)
