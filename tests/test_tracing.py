import json

import anyio
import pytest
from mcp import Client

from tender_scout.server import build_server
from tender_scout.tracing import summarize, traced
from tender_scout.cli import main as cli_main


def test_off_by_default(tmp_path, monkeypatch):
    monkeypatch.delenv("TENDER_SCOUT_TRACE", raising=False)
    assert traced("t")(lambda: 1)() == 1
    assert not list(tmp_path.iterdir())


def test_records_ok_and_error(tmp_path, monkeypatch):
    sink = tmp_path / "t.jsonl"
    monkeypatch.setenv("TENDER_SCOUT_TRACE", str(sink))

    @traced("boom")
    def boom(x=1):
        raise ValueError("bad input")

    traced("fine")(lambda x=1: {"results": [1, 2]})(x=2)
    with pytest.raises(ValueError):
        boom(x=3)
    spans = [json.loads(l) for l in sink.read_text().splitlines()]
    assert [s["outcome"] for s in spans] == ["ok", "error"]
    assert spans[0]["result_size"] == 2 and spans[1]["error"] == "bad input"
    s = summarize(sink)
    assert s["boom"]["error_rate"] == 1.0 and s["fine"]["calls"] == 1


def test_mcp_tool_call_is_traced_and_schema_kept(tmp_path, monkeypatch, capsys):
    sink = tmp_path / "t.jsonl"
    monkeypatch.setenv("TENDER_SCOUT_TRACE", str(sink))

    async def run():
        async with Client(build_server(client=object())) as c:
            tools = {t.name: t for t in (await c.list_tools()).tools}
            assert "publication_number" in tools["get_tender"].input_schema["properties"]
            r = await c.call_tool("get_tender", {"publication_number": "not-a-number"})
            return r

    r = anyio.run(run)
    assert r.is_error
    span = json.loads(sink.read_text().splitlines()[0])
    assert span["tool"] == "get_tender" and span["outcome"] == "error"
    cli_main(["traces", str(sink)])
    assert '"get_tender"' in capsys.readouterr().out
