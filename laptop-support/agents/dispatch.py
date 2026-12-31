"""Dispatch agent for technician and work-order assignment."""

from mcp_adapter import call_mcp_tool
from state import SupportState


def validate_dispatch_input(state: SupportState) -> None:
    device = state.get("device") or {}

    serial = device.get("serial")

    if not serial or not serial.strip():
        raise ValueError("Dispatch requires a device serial number.")


def lookup_device(state: SupportState, get_device_fn) -> dict:
    validate_dispatch_input(state)

    serial = state["device"]["serial"]

    device_info = get_device_fn(serial=serial)

    return device_info


def lookup_warranty(state: SupportState, check_warranty_fn) -> dict:
    validate_dispatch_input(state)

    serial = state["device"]["serial"]

    warranty = check_warranty_fn(serial=serial)

    return warranty


def lookup_diagnostics(state: SupportState, diagnostics_fn) -> dict:
    validate_dispatch_input(state)

    serial = state["device"]["serial"]

    diagnostics = diagnostics_fn(serial=serial)

    return diagnostics


def lookup_parts(
    part_name: str,
    region: str,
    check_parts_fn,
) -> dict:
    return check_parts_fn(
        part_name=part_name,
        region=region,
    )


def lookup_technician_slots(
    region: str,
    service_mode: str,
    get_slots_fn,
) -> dict:
    return get_slots_fn(
        pincode_region=region,
        service_mode=service_mode,
    )


def can_create_dispatch_order(
    warranty_approved: bool,
    parts_available: bool,
    slots: list[dict],
) -> bool:
    return warranty_approved and parts_available and bool(slots)


def determine_dispatch_action(
    warranty_approved: bool,
    parts_available: bool,
    slots: list[dict],
) -> str:
    if not warranty_approved:
        return "review"

    if not parts_available:
        return "await_parts"

    if not slots:
        return "await_slot"

    return "create_order"


def create_order(order_details: dict, create_order_fn) -> dict:
    return create_order_fn(**order_details)


def run_dispatch(
    state,
    device_fn,
    warranty_fn,
    diagnostics_fn,
    parts_fn,
    slots_fn,
    create_order_fn,
    *,
    region,
    service_mode,
    order_details,
):
    validate_dispatch_input(state)

    lookup_device(state, device_fn)
    warranty = lookup_warranty(state, warranty_fn)
    diagnostics = lookup_diagnostics(state, diagnostics_fn)

    if not diagnostics.get("fault_detected") or not diagnostics.get("part"):
        return {"action": "review", "order": None}

    parts = lookup_parts(
        part_name=diagnostics["part"],
        region=region,
        check_parts_fn=parts_fn,
    )

    slots = lookup_technician_slots(
        region=region,
        service_mode=service_mode,
        get_slots_fn=slots_fn,
    )

    action = determine_dispatch_action(
        warranty_approved=warranty["active"],
        parts_available=parts["available"],
        slots=slots["slots"],
    )

    if action != "create_order":
        return {
            "action": action,
            "order": None,
        }

    order = create_order(order_details, create_order_fn)

    return {
        "action": action,
        "order": order,
    }


async def run_dispatch_async(
    state: SupportState,
    client,
    *,
    part_name: str,
    service_approved: bool = False,
    service_mode: str = "onsite",
) -> dict:
    """Check dispatch requirements and create an approved work order."""

    validate_dispatch_input(state)
    serial = state["device"]["serial"].strip()
    category = state.get("category")

    if not category:
        raise ValueError("Dispatch requires an issue category.")

    if service_mode not in {"onsite", "carry-in", "mail-in"}:
        raise ValueError("Invalid service mode.")

    if not part_name or not part_name.strip():
        return {"action": "review", "order": None}

    part_name = part_name.strip()

    device = await call_mcp_tool(
        client,
        "get_device_info",
        {"serial": serial},
    )

    if not device.get("found"):
        return {"action": "review", "order": None}

    customer_id = device.get("customer_id")
    model = device.get("model")
    region = device.get("pincode")

    if not all([customer_id, model, region]):
        return {"action": "review", "order": None}

    warranty = await call_mcp_tool(
        client,
        "check_warranty",
        {"serial": serial},
    )

    if not warranty.get("found") or not service_approved:
        return {"action": "review", "order": None}

    diagnostics = await call_mcp_tool(
        client,
        "run_diagnostics",
        {"serial": serial},
    )

    if (
        not diagnostics.get("found")
        or not diagnostics.get("hardware_fault_detected")
        or diagnostics.get("fleet_software_issue")
    ):
        return {"action": "review", "order": None}

    parts = await call_mcp_tool(
        client,
        "check_parts_inventory",
        {
            "compatible_model": model,
            "pincode_region": region,
            "issue_category": category,
            "part_name": part_name,
        },
    )

    if not parts.get("available"):
        return {"action": "await_parts", "order": None}

    slots = await call_mcp_tool(
        client,
        "get_technician_slots",
        {
            "pincode_region": region,
            "service_mode": service_mode,
        },
    )

    available_slots = slots.get("slots", [])

    if not available_slots:
        return {"action": "await_slot", "order": None}

    slot = available_slots[0]

    if not all(slot.get(key) for key in ("slot_id", "slot_window", "queue_name")):
        return {"action": "review", "order": None}

    order_details = {
        "serial": serial,
        "customer_id": customer_id,
        "issue_category": category,
        "part_name": part_name,
        "service_mode": service_mode,
        "slot_id": slot["slot_id"],
        "slot_window": slot["slot_window"],
        "priority": "P2",
        "queue_name": slot["queue_name"],
        "summary": (
            f"{category} issue. "
            f"Diagnosis: {diagnostics.get('diagnosis', 'hardware fault')}."
        ),
    }

    order = await call_mcp_tool(
        client,
        "create_dispatch_order",
        order_details,
    )

    if not order.get("created"):
        return {"action": "review", "order": None}

    return {
        "action": "created",
        "order": order["work_order"],
    }


def make_async_dispatch_node(
    client,
    *,
    part_name: str,
    service_approved: bool,
    service_mode: str = "onsite",
):
    async def dispatch_node(state: SupportState) -> dict:
        result = await run_dispatch_async(
            state,
            client,
            part_name=part_name,
            service_approved=service_approved,
            service_mode=service_mode,
        )

        return {
            "dispatch_order": result,
            "trace": ["async_dispatch"],
        }

    return dispatch_node

