# Observability plan

## Traces

One trace per user request, one span per step: search (query, notice count,
TED latency, retries), qualify (notice, model, tokens in/out, cost, verdict,
failed gates), brief (tokens, cost). Notice text stays out of traces; the
publication number is enough to find it again.

## Logs already in place

- `ingest_log` table: every ingest run has an id, and every notice in it is
  logged as inserted, updated, unchanged or rejected, with a reason
  (missing fields, unknown notice type).
- TED retries are logged with attempt number, wait and cause.

## Dashboards and alerts

| Signal | Why | Alert when |
|---|---|---|
| Notices ingested per day | TED or the query broke | 0 on a weekday |
| Unknown notice types per run | TED schema drift | Any (first live run found two: pin-only, pin-rtl) |
| TED retries and failures | Upstream health | Failure rate above 5% over 1 hour |
| Cost per notice, per model | Cost levers working or not | +30% week over week |
| Verdict mix (bid/review/no-bid) | Model or prompt drift | Bid share moves more than 15 points week over week |
| Human overrides of verdicts | Real-world accuracy | Override rate above 25% |
