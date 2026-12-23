"""Smoke test a running Tender Scout container: lists tools, makes one good and one bad call.

  docker run -d --name ts -p 8000:8000 tender-scout
  python scripts/smoke_http.py http://127.0.0.1:8000/mcp
"""

import sys

import anyio
from mcp import Client

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/mcp"


async def main() -> None:
    async with Client(URL) as c:
        tools = sorted(t.name for t in (await c.list_tools()).tools)
        assert tools == ["check_gates", "get_tender", "search_tenders", "upcoming_deadlines"], tools
        ok = await c.call_tool("search_tenders", {"cpv": ["72000000"], "countries": ["DEU"], "limit": 1})
        bad = await c.call_tool("get_tender", {"publication_number": "bad"})
        assert bad.is_error, "invalid input must be rejected"
        print(f"tools ok; live search error={ok.is_error}; invalid input rejected")


anyio.run(main)
