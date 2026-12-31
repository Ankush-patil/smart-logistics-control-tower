import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agents.dispatch import run_dispatch_async


async def main():
    server_path = Path(__file__).resolve().parent / "mcp_server.py"

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_path)],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()

            state = {
                "category": "thermal",
                "device": {
                    "serial": "NXB-PRO-104",
                },
            }

            result = await run_dispatch_async(
                state,
                client,
                part_name="cooling fan",
                service_approved=True,
                service_mode="onsite",
            )

            print("\nDispatch result")
            print(result)


if __name__ == "__main__":
    asyncio.run(main())