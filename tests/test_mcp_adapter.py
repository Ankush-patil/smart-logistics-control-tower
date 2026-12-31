import asyncio

from mcp_adapter import call_mcp_tool


def test_call_mcp_tool_returns_structured_content():
    class FakeResult:
        isError = False
        structuredContent = {
            "serial": "ABC123",
            "model": "MacBook Pro M2",
        }
        content = []

    class FakeClient:
        async def call_tool(self, name, arguments):
            return FakeResult()

    result = asyncio.run(
        call_mcp_tool(
            FakeClient(),
            "get_device_info",
            {"serial": "ABC123"},
        )
    )

    assert result["serial"] == "ABC123"
    assert result["model"] == "MacBook Pro M2"

import pytest


def test_call_mcp_tool_raises_on_error():
    class FakeResult:
        isError = True

    class FakeClient:
        async def call_tool(self, name, arguments):
            return FakeResult()

    with pytest.raises(RuntimeError, match="MCP tool failed"):
        asyncio.run(
            call_mcp_tool(
                FakeClient(),
                "get_device_info",
                {"serial": "ABC123"},
            )
        )

def test_call_mcp_tool_returns_json_text():
    class FakeText:
        type = "text"
        text = '{"serial": "ABC123", "model": "MacBook Pro M2"}'

    class FakeResult:
        isError = False
        structuredContent = None
        content = [FakeText()]

    class FakeClient:
        async def call_tool(self, name, arguments):
            return FakeResult()

    result = asyncio.run(
        call_mcp_tool(
            FakeClient(),
            "get_device_info",
            {"serial": "ABC123"},
        )
    )

    assert result["serial"] == "ABC123"
    assert result["model"] == "MacBook Pro M2"

import json

import pytest


def test_call_mcp_tool_rejects_invalid_json():
    class FakeText:
        type = "text"
        text = "Device found"

    class FakeResult:
        isError = False
        structuredContent = None
        content = [FakeText()]

    class FakeClient:
        async def call_tool(self, name, arguments):
            return FakeResult()

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(
            call_mcp_tool(
                FakeClient(),
                "get_device_info",
                {"serial": "ABC123"},
            )
        )