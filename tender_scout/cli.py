"""tender-scout ingest: pull recent notices from TED into a local SQLite store."""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta

from .store import NoticeStore
from .ted import FIELDS, build_query, http_transport


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="tender-scout")
    sub = p.add_subparsers(dest="cmd", required=True)
    ing = sub.add_parser("ingest", help="fetch notices from TED into a SQLite store")
    ing.add_argument("--db", default="tenders.sqlite")
    ing.add_argument("--cpv", nargs="+", default=["72000000"])
    ing.add_argument("--countries", nargs="+", default=["DEU"])
    ing.add_argument("--days", type=int, default=14)
    ing.add_argument("--limit", type=int, default=100)
    tr = sub.add_parser("traces", help="summarise a trace file written with TENDER_SCOUT_TRACE")
    tr.add_argument("file")
    args = p.parse_args(argv)
    if args.cmd == "traces":
        from pathlib import Path

        from .tracing import summarize
        print(json.dumps(summarize(Path(args.file)), indent=1))
        return

    since = (date.today() - timedelta(days=args.days)).isoformat()
    # All notice types, not only open calls: awards and changes close or alter procedures.
    query = build_query(cpv=args.cpv, countries=args.countries, published_since=since, open_only=False)
    data = http_transport({"query": query, "fields": FIELDS, "limit": min(args.limit, 250)})
    store = NoticeStore(args.db)
    report = store.ingest(data.get("notices", []))
    print(json.dumps({"query": query, **report.to_dict(), "open_procedures": len(store.open_procedures())}, indent=1))


if __name__ == "__main__":
    main()
