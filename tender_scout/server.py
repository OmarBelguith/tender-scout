"""MCP server exposing TED tender search to Claude, ChatGPT or any MCP client.

All tools are read-only. Output is bounded (max 50 notices, descriptions
truncated) so one call cannot flood the model's context.
"""

from __future__ import annotations

from datetime import date, timedelta

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel

import json
import os
from pathlib import Path

from . import gates
from .tracing import traced
from .ted import InvalidInput, TedClient, TedUnavailable, Tender, build_query, days_left

READ_ONLY = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=True)


class TenderOut(BaseModel):
    publication_number: str
    title: str
    buyer: str
    buyer_country: str | None
    published: str | None
    deadline: str | None
    days_left: int | None
    cpv: list[str]
    estimated_value: float | None
    currency: str | None
    description: str
    url: str


class SearchResult(BaseModel):
    query: str
    count: int
    tenders: list[TenderOut]
    attribution: str = "Source: TED, ted.europa.eu (EU Publications Office)"


def _out(t: Tender, today: date | None = None) -> TenderOut:
    return TenderOut(
        publication_number=t.publication_number,
        title=t.title,
        buyer=t.buyer,
        buyer_country=t.buyer_country,
        published=t.published,
        deadline=t.deadline,
        days_left=days_left(t.deadline, today),
        cpv=t.cpv,
        estimated_value=t.estimated_value,
        currency=t.currency,
        description=t.description,
        url=t.url,
    )


DEFAULT_PROFILE = Path(__file__).resolve().parent.parent / "profiles" / "nordlicht-it.json"


def build_server(client: TedClient | None = None, profile: dict | None = None) -> MCPServer:
    client = client or TedClient()
    profile = profile or json.loads(DEFAULT_PROFILE.read_text())
    mcp = MCPServer("tender-scout")

    @mcp.tool(
        title="Search EU tenders",
        description=(
            "Search open EU public tenders on TED. Filter by CPV codes (8 digits, e.g. 72000000 "
            "for IT services), countries of performance (ISO alpha-3, e.g. DEU, AUT, FRA), "
            "publication date (YYYY-MM-DD) and keywords. Returns at most `limit` notices (max 50)."
        ),
        annotations=READ_ONLY,
    )
    @traced("search_tenders")
    def search_tenders(
        cpv: list[str] | None = None,
        countries: list[str] | None = None,
        published_since: str | None = None,
        keywords: list[str] | None = None,
        limit: int = 20,
    ) -> SearchResult:
        try:
            query = build_query(cpv=cpv, countries=countries, published_since=published_since, keywords=keywords)
            tenders = [_out(t) for t in client.search(query, limit=limit)]
        except (InvalidInput, TedUnavailable) as exc:
            raise ToolError(str(exc)) from exc
        return SearchResult(query=query, count=len(tenders), tenders=tenders)

    @mcp.tool(
        title="Get one tender",
        description="Fetch one TED notice by publication number, e.g. 832181-2026.",
        annotations=READ_ONLY,
    )
    @traced("get_tender")
    def get_tender(publication_number: str) -> TenderOut:
        try:
            tender = client.get(publication_number)
        except (InvalidInput, TedUnavailable) as exc:
            raise ToolError(str(exc)) from exc
        if tender is None:
            raise ToolError(f"No TED notice {publication_number}")
        return _out(tender)

    @mcp.tool(
        title="Tenders closing soon",
        description=(
            "Open tenders for the given CPV codes and countries whose submission deadline falls "
            "within the next `days` days, soonest first."
        ),
        annotations=READ_ONLY,
    )
    @traced("upcoming_deadlines")
    def upcoming_deadlines(
        cpv: list[str],
        countries: list[str],
        days: int = 14,
        limit: int = 20,
    ) -> SearchResult:
        days = max(1, min(int(days), 90))
        since = (date.today() - timedelta(days=60)).isoformat()
        try:
            query = build_query(cpv=cpv, countries=countries, published_since=since)
            found = client.search(query, limit=50)
        except (InvalidInput, TedUnavailable) as exc:
            raise ToolError(str(exc)) from exc
        closing = []
        for t in found:
            left = days_left(t.deadline)
            if left is not None and 0 <= left <= days:
                closing.append(_out(t))
        closing.sort(key=lambda t: t.days_left if t.days_left is not None else 999)
        closing = closing[: max(1, min(int(limit), 50))]
        return SearchResult(query=query, count=len(closing), tenders=closing)

    @mcp.tool(
        title="Check hard bid gates",
        description=(
            "Check a tender against the company's hard gates in code: days to deadline, estimated value, "
            "country of performance, plus keyword flags for services we don't offer and certifications we "
            "lack. A 'fail' is final and means no-bid. A 'flag' needs confirmation from the notice text."
        ),
        annotations=READ_ONLY,
    )
    @traced("check_gates")
    def check_gates(publication_number: str) -> dict:
        try:
            tender = client.get(publication_number)
        except (InvalidInput, TedUnavailable) as exc:
            raise ToolError(str(exc)) from exc
        if tender is None:
            raise ToolError(f"No TED notice {publication_number}")
        return gates.check(tender, profile).to_dict()

    return mcp


def main() -> None:
    """stdio by default; TENDER_SCOUT_TRANSPORT=http serves streamable HTTP (used in the container)."""
    server = build_server()
    if os.environ.get("TENDER_SCOUT_TRANSPORT", "stdio") == "http":
        server.run("streamable-http", host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "8000")))
    else:
        server.run()


if __name__ == "__main__":
    main()
