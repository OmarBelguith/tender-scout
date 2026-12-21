# Tender Scout

Tender Scout helps a bid team decide which EU public tenders to bid on. It
reads live notices from TED, the EU's official tender database, and gives a
first-pass bid or no-bid with quotes from the notice. A person makes the final
call.

The customer in this repo is a made-up 180-person IT services company in
Hamburg ([profile](profiles/nordlicht-it.json)). The tenders are real: in
December 2026 alone, TED published 232 open IT-services notices for Germany,
mostly in German.

## What's here (v0.3)

- **MCP server** ([`tender_scout/server.py`](tender_scout/server.py)) with four
  read-only tools: `search_tenders`, `get_tender`, `upcoming_deadlines`,
  `check_gates`. It
  works in Claude Code, Claude Desktop, and any other MCP client.
- **Agent Skill** ([`skills/qualify-tender`](skills/qualify-tender/SKILL.md)):
  hard gates first (services we don't offer, missing certifications, deadline
  too close, value out of range), then a 1-5 fit score with quotes from the
  notice.
- **Snapshot for evals** ([`data/`](data/)): 60 real notices from 19 Dec 2026,
  plus a labelling sheet. Human bid/no-bid labels are the ground truth for the
  eval set.

- **Hard gates in code** ([`tender_scout/gates.py`](tender_scout/gates.py),
  MCP tool `check_gates`): deadline, value and country are decided by code,
  never by the model, and `final_decision()` gives code the last word: a
  model saying "bid" on a failed gate still ends as no-bid. Keyword matches
  (SAP, BSI C5...) only raise flags for the model or a person to confirm. On
  the 60-notice snapshot, code alone settles 9 tenders as no-bid with zero
  model tokens, and flags 15 more.
- **Idempotent ingestion** ([`tender_scout/store.py`](tender_scout/store.py)):
  `tender-scout ingest` pulls recent notices into SQLite. Re-runs change
  nothing, award notices that arrive before their call for tenders still
  close the procedure, corrigenda move deadlines, unknown notice types are
  flagged instead of dropped, and every run is audited. The first live run
  caught two notice types the code didn't know yet.
- **Polite, resilient TED client** ([`tender_scout/resilience.py`](tender_scout/resilience.py)):
  token-bucket rate limit, retries with exponential backoff and jitter on
  429/5xx, `Retry-After` respected, no retries on bad queries.
- **Plans**: [eval plan](docs/eval-plan.md),
  [observability plan](docs/observability.md),
  [security and permissions](docs/security.md) (including a lethal-trifecta
  audit: the agent has no outbound channel, by design).

## Design choices

- **Inputs are validated before they reach the TED query.** CPV codes,
  country codes, dates and keywords are checked against strict patterns, so a
  model can't inject query syntax through a tool call. Tests cover this.
- **Output is bounded.** At most 50 notices per call, and descriptions are cut
  at 1,500 characters, so one tool call can't flood the model's context.
- **Notice text is treated as data.** The skill tells the model to ignore
  instructions found inside a notice.
- **TED outages come back as tool errors**, not crashes, so the agent can say
  "TED is down" instead of failing silently.

## Run it

```bash
pip install -e ".[dev]"
pytest -q                       # 32 tests, no network needed
tender-scout ingest --days 14   # live TED notices into tenders.sqlite
tender-scout-mcp                # MCP server over stdio
```

Claude Code:

```bash
claude mcp add tender-scout -- tender-scout-mcp
```

Then ask: *"Which IT tenders in Germany close in the next 10 days, and which
fit profiles/nordlicht-it.json?"*

## Roadmap

1. Bid/no-bid labels for the 60 notices (human), then an eval in CI with
   Promptfoo: decision precision/recall, deadline accuracy, cost per notice,
   p50 latency, Claude vs GPT.
2. Agent with the OpenAI Agents SDK: searcher, qualifier and brief writer as
   handoffs, with guardrails and tracing. Trajectory evals and pass^k.
3. Retrieval: match notices to the company profile with keyword search vs
   hybrid search plus reranking, measured on the same labels.
4. Cost levers: route easy notices to a small model, cache the fixed profile
   prompt, cap agent loops, and track cost per notice before and after.
5. A live demo, and the same MCP server as a ChatGPT app.

## Data and licence

Tender notices come from [TED](https://ted.europa.eu) (EU Publications Office)
and may be reused with attribution under Commission Decision 2011/833/EU.
