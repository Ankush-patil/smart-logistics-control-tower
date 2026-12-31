import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from mcp_adapter import call_mcp_tool


async def main():
    server_path = Path(__file__).resolve().parent / "mcp_server.py"

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_path)],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()

            # 1. Discover tools
            tools = await client.list_tools()

            print("Available MCP tools")
            for tool in tools.tools:
                print(f"- {tool.name}")

            # 2. Get device information
            device = await call_mcp_tool(
                client,
                "get_device_info",
                {"serial": "NXB-PRO-104"},
            )

            print("\nDevice found:", device.get("found"))
            print("Model:", device.get("model"))

            # 3. Run diagnostics
            diagnostics = await call_mcp_tool(
                client,
                "run_diagnostics",
                {"serial": "NXB-PRO-104"},
            )

            print("Diagnosis:", diagnostics.get("diagnosis"))


if __name__ == "__main__":
    asyncio.run(main())