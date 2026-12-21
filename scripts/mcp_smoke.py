"""End-to-end check of a running GrantFinder MCP endpoint with the official MCP client.

    python -m scripts.mcp_smoke http://127.0.0.1:8010/mcp
    python -m scripts.mcp_smoke https://<public-host>/mcp

Lists the tools and calls each one once (read-only). Exit code 0 = all checks passed.
"""

import asyncio
import json
import sys

from mcp import Client

EXPECTED_TOOLS = {"search_opportunities", "get_opportunity_details", "get_upcoming_deadlines", "list_programmes"}


async def run(url: str) -> int:
    async with Client(url) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
        print("tools:", sorted(tools))
        if set(tools) != EXPECTED_TOOLS:
            print("FAIL: unexpected tool list")
            return 1
        if not all(t.annotations and t.annotations.read_only_hint for t in tools.values()):
            print("FAIL: a tool is not marked read-only")
            return 1

        def data(result):
            if result.is_error:
                raise RuntimeError(result.content[0].text)
            return json.loads(result.content[0].text)

        deadlines = data(await client.call_tool("get_upcoming_deadlines", {"days": 30}))
        print(f"get_upcoming_deadlines(30): {deadlines['count']} ->",
              [(i["deadline"], i["title"]) for i in deadlines["items"]])
        search = data(await client.call_tool("search_opportunities",
                                             {"trl": 6, "consortium_requirement": "solo_allowed"}))
        print(f"search_opportunities(trl=6, solo): total={search['total']}, "
              f"excluded_unknown_trl={search['excluded_unknown_trl']}")
        if search["items"]:
            first_id = search["items"][0]["id"]
            detail = data(await client.call_tool("get_opportunity_details", {"opportunity_id": first_id}))
            print(f"get_opportunity_details({first_id}): found={detail['found']}, "
                  f"title={detail['opportunity']['title']!r}")
        missing = data(await client.call_tool("get_opportunity_details", {"opportunity_id": 999999}))
        print(f"get_opportunity_details(999999): found={missing['found']}, message={missing['message']!r}")
        programmes = data(await client.call_tool("list_programmes", {}))
        print(f"list_programmes: {programmes['count']}")
        if missing["found"]:
            return 1
    print("OK")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(asyncio.run(run(sys.argv[1])))
