# Runbook: Tender Scout MCP server

**What runs.** One container serving MCP over streamable HTTP on port 8000
(`/mcp`). It is read-only against the public TED API, holds no secrets and
writes one trace line per tool call to `/data/traces.jsonl`.

## Deploy

```bash
docker build -t tender-scout .
docker run -d --name ts -p 8000:8000 -v ts-data:/data --restart unless-stopped tender-scout
python scripts/smoke_http.py http://127.0.0.1:8000/mcp     # must print "tools ok"
```

Behind a corporate proxy, pass `-e HTTPS_PROXY=...`. To use a company
profile other than the default, mount it over `/app/profiles/nordlicht-it.json`.

## Daily check (2 minutes)

```bash
docker ps --filter name=ts --format '{{.Status}}'        # "healthy"
docker exec ts tender-scout traces /data/traces.jsonl    # per-tool calls, error rate, p50/p95 ms
```

| Signal | Normal | Act when |
|---|---|---|
| Container health | healthy | unhealthy for more than 5 min |
| `error_rate` per tool | below 0.05 | above 0.2 in a day |
| `p95_ms` search_tenders | below 3,000 | above 10,000 |
| `last_error` | empty or input errors | "TED unavailable" repeated |

## When something breaks

| Symptom | Likely cause | Fix |
|---|---|---|
| Every call: "TED unavailable" | TED down, or proxy / egress blocked | `curl -sI https://api.ted.europa.eu` from the host; wait or fix egress. The client already retries with backoff |
| Errors on valid publication numbers | TED changed its format | Run `tender-scout ingest --db /data/x.sqlite --days 2`; the store's audit flags missing fields. Open an issue with the notice id |
| Agent calls a tool with wrong arguments | Model error | Look up the call in the trace by `trace_id`; inputs are validated, so it is rejected, not run |
| Gate result looks wrong | Profile limits out of date | Fix the profile JSON, restart, re-check that notice with `check_gates` |
| Slow searches | TED rate limiting | The token bucket allows 2 req/s; lower agent concurrency |

## Roll back

Images are tagged per release. `docker rm -f ts`, then run the previous tag.
No data migration: the trace file is append-only and the server is stateless.

## Debugging one bad answer

1. Note the time and the notice id from the bid manager.
2. `grep <notice id> /data/traces.jsonl` shows each tool call, its
   arguments, outcome and duration.
3. Re-run `check_gates` on that notice. If code and model disagree, code wins
   (`gates.final_decision`).
4. Add the notice to the eval set with the bid manager's label, so it can't
   regress silently.
