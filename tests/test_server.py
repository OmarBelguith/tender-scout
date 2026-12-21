import json
from pathlib import Path

import pytest
from mcp import Client

from tender_scout.server import build_server
from tender_scout.ted import TedClient

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "search_response.json").read_text())


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def server():
    return build_server(TedClient(transport=lambda payload: FIXTURE))


@pytest.mark.anyio
async def test_tools_are_listed_read_only(server):
    async with Client(server) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
    assert set(tools) == {"search_tenders", "get_tender", "upcoming_deadlines", "check_gates"}
    assert all(t.annotations.read_only_hint for t in tools.values())


@pytest.mark.anyio
async def test_search_returns_structured_tenders(server):
    async with Client(server) as client:
        result = await client.call_tool("search_tenders", {"cpv": ["72000000"], "countries": ["DEU"], "limit": 3})
    assert not result.is_error
    data = result.structured_content
    assert data["count"] == len(FIXTURE["notices"])
    assert "ted.europa.eu" in data["attribution"]


@pytest.mark.anyio
async def test_bad_input_is_a_tool_error_not_a_crash(server):
    async with Client(server) as client:
        result = await client.call_tool("search_tenders", {"countries": ["Germany"]})
    assert result.is_error


@pytest.mark.anyio
async def test_ted_outage_is_reported_as_tool_error():
    from tender_scout.ted import TedUnavailable

    def down(payload):
        raise TedUnavailable("TED could not be reached: test")

    async with Client(build_server(TedClient(transport=down))) as client:
        result = await client.call_tool("search_tenders", {"cpv": ["72000000"]})
    assert result.is_error
    assert "could not be reached" in result.content[0].text
