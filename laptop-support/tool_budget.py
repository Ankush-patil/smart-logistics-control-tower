from collections.abc import Callable
from typing import Any

MAX_TOOL_CALLS = 10


def reserve_tool_call(tool_call_count: int) -> int:
    """Reserve one tool call within the allowed budget."""
    if tool_call_count >= MAX_TOOL_CALLS:
        raise ValueError("Tool call limit reached.")

    return tool_call_count + 1


def execute_budgeted_tool(
    tool: Callable[[], Any],
    tool_call_count: int,
) -> dict[str, Any]:
    """Execute one tool within the allowed budget."""

    updated_count = reserve_tool_call(tool_call_count)

    try:
        result = tool()
    except Exception as exc:
        return {
            "tool_call_count": updated_count,
            "tool_result": {
                "status": "error",
                "error_type": type(exc).__name__,
            },
        }

    return {
        "tool_call_count": updated_count,
        "tool_result": {
            "status": "success",
            "data": result,
        },
    }
