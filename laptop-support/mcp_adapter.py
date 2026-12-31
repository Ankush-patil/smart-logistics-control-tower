import json


async def call_mcp_tool(client, tool_name: str, arguments: dict) -> dict:
    result = await client.call_tool(tool_name, arguments)

    is_error = getattr(
        result, "isError", getattr(result, "is_error", False)
    )
    if is_error:
        raise RuntimeError(f"MCP tool failed: {tool_name}")

    structured = getattr(result, "structuredContent", None)
    if structured is None:
        structured = getattr(result, "structured_content", None)

    if isinstance(structured, dict):
        return structured

    for item in getattr(result, "content", []):
        if item.type == "text":
            data = json.loads(item.text)
            if isinstance(data, dict):
                return data

    raise ValueError(f"Unexpected response from {tool_name}")