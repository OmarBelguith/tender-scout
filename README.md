# Tender Scout

Tender Scout helps a bid team decide which EU public tenders to bid on. It
reads live notices from TED, the EU's official tender database, and gives a
first-pass bid or no-bid with quotes from the notice. A person makes the final
call.

The customer in this repo is a made-up 180-person IT services company in
Hamburg ([profile](profiles/nordlicht-it.json)). The tenders are real: in
December 2026 alone, TED published 232 open IT-services notices for Germany,
mostly in German.

## What's here (v0.4)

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

## Eval results so far

Frozen set: 60 real notices, labelled by a person (26 bid, 5 review, 29
no-bid). [How the labels were made, and their limits](data/LABELS.md).

| System | Accuracy (all 60) | Accuracy (judgement-only, n=49) | Cost |
|---|---:|---:|---:|
| Always "no-bid" (majority) | 48% | 41% | 0 |
| TF-IDF + logistic regression, leave-one-out | 55% | 59% | 0 |
| Rules only (code gates) | 70% | 67% | 0 |
| LLM qualifier + gates, Claude Haiku 5.5 | 57% | 51% | $0.04 per 60 |
| LLM qualifier + gates, GPT-6 Luna | 55% | 47% | $0.02 per 60 |

Rules alone beat the text classifier: on 60 examples, a model trained on the
words can't learn the company's constraints, while three hard gates encode
them directly. Rules never predict "review", which caps their macro F1. Both LLMs are far stricter than the human labeller: they almost never
say "bid" (bid recall 19%) but are never wrong when they do (bid precision
100%, no-bid recall 90-97%). They mark notices outside the profile's listed
strengths (a Moodle platform, an ERP, a backup system) as low fit, where the
labeller would still bid. That was a calibration gap between the skill's fit
rubric and the bid manager. Round 1 fixed the rubric on a frozen 30-row
calibration half and scored the held-out half once. Both models reached 63%
on held-out (bid recall 39-46%, up from 8-15%), against 67% for the rules.
[Calibration write-up](evals/CALIBRATION.md).
Since then, code decides more: hard-gate failures skip the model, and every quote
the model gives is checked against the notice ([write-up](evals/CODE_FIRST.md)). Full
tables: [`evals/results/baselines.md`](evals/results/baselines.md).

```bash
pip install -e ".[dev,eval]"
python -m evals.baselines                                      # free
python -m evals.run_llm --model anthropic/claude-haiku-5.5 --dry-run
python -m evals.run_llm --model anthropic/claude-haiku-5.5 --max-usd 0.50
```

## Pilot pack and operations

- **Pilot pack** ([pilot/](pilot/)): a one-page executive summary, a
  cost-savings model with every input tagged measured / sourced / assumption,
  a runbook and an acceptance checklist.
- **Container**: `docker build -t tender-scout . && docker run -p 8000:8000 tender-scout`
  serves MCP over streamable HTTP at `/mcp`. It runs as a non-root user and has a
  healthcheck. CI builds it and smoke-tests it (`scripts/smoke_http.py`).
- **Tracing**: set `TENDER_SCOUT_TRACE=traces.jsonl` to get one line per tool
  call (tool, arguments, outcome, error, duration).
  `tender-scout traces traces.jsonl` prints the error rate and p50/p95
  latency per tool.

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
pytest -q                       # 39 tests, no network needed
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
