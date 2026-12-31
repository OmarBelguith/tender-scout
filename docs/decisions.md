# Design decisions, and what I'd say if challenged

Each entry: the choice, the alternatives I rejected, the trade-off, and what
would make me change it. Numbers point to files in this repo.

## 1. An MCP server, not a custom API or a framework plugin
- **Chose:** four read-only MCP tools (`server.py`), plus one skill that says how to use them.
- **Rejected:** a REST API (every agent client would need its own glue) and a
  LangChain tool (ties the customer to one framework).
- **Trade-off:** MCP is young; transports and auth still move between SDK versions (2.x changed imports).
- **Change if:** the customer has no MCP-capable client. The core (`ted.py`, `gates.py`) has no MCP dependency, so a REST wrapper is a day.

## 2. Hard rules in code, the model only for fit
- **Chose:** deadline, value and country are checked in `gates.py`. A failure is final, and the model isn't even called (`qualifier.py`).
- **Rejected:** putting the limits in the prompt. The first eval showed the model
  following its own idea of fit, so rules in prose are suggestions.
- **Trade-off:** code rules are blunt. A tender just over the value limit is rejected even if a partner bid would make sense.
- **Change if:** the bid team wants exceptions. Then they become a reviewed "override" with a reason, not a softer prompt.

## 3. Check the model's quotes in code
- **Chose:** every quoted fragment must appear, in order, in the notice (`evidence.py`). A "bid" with an unverified quote goes to a person.
- **Rejected:** an LLM judge for faithfulness. It's the weakest layer, it costs a second call, and it can be wrong in the same way as the first model.
- **Trade-off:** one correct held-out bid became "review" (63% → 60% for Haiku). 15 of 277 quotes failed, mostly changed word endings.
- **Change if:** reviewers say near-quotes waste their time. Then allow a small edit distance per word, measured on the same cached runs.

## 4. Evaluate against a person's labels, on a frozen split
- **Chose:** 60 real notices labelled by a bid manager, then a 30/30 split fixed before any prompt change. The held-out half was scored once (`evals/CALIBRATION.md`).
- **Rejected:** tuning on all 60 (it would report the overfit number, 70% instead of 63%), and synthetic tenders (too clean).
- **Trade-off:** 30 rows can't separate 63% from 67%. One labeller, and 4 labels were changed after seeing the rules (`data/LABELS.md`).
- **Change if:** more labels arrive. The next step is more data and a second labeller, not more prompt work.

## 5. Baselines before models
- **Chose:** majority class, TF-IDF + logistic regression, and rules-only, all free (`evals/baselines.py`).
- **Why it matters:** rules alone beat both LLMs on accuracy. Without the baseline, "the AI scores 63%" sounds good.
- **What the LLM adds anyway:** an explanation with quotes, and "review" calls the rules can't make.

## 6. Small models, behind a spend cap
- **Chose:** Claude Haiku 5.5 and GPT-6 Luna through OpenRouter, with a `--max-usd` cap, a dry-run estimate and a per-prompt cache (`evals/run_llm.py`). Total spend so far is about $0.16.
- **Rejected:** a frontier model by default. It would cost about 20× more, with no evidence it fixes a calibration problem.
- **Change if:** the cheap models plateau on more labels. Then run one bigger model on the held-out half only, with a stated budget.

## 7. Resilience around a public API I don't control
- **Chose:** token bucket at 2 req/s, retries with full jitter that respect Retry-After, and a clear "TED unavailable" error (`resilience.py`).
- **Ingest:** idempotent on a content hash, procedure status rebuilt from all notice types (late awards, corrections), and missing fields flagged (`store.py`).
- **Rejected:** a queue and a worker (too much for 600 notices a month).

## 8. Security: remove a leg of the lethal trifecta
- **Chose:** no tool can send data out. Notice text is fenced as data in the prompt, and inputs are validated with regexes before they reach the TED query (`docs/security.md`).
- **Trade-off:** no email digests from the agent itself. A digest would be written to a file a person sends.

## 9. One container, traces as JSON lines
- **Chose:** a non-root container with a healthcheck, and one trace line per tool call, summarised by `tender-scout traces` (`tracing.py`).
- **Rejected:** OpenTelemetry plus a collector. It's right at scale, but heavy for a one-container pilot. The span fields map onto it later.
- **Change if:** it runs next to other services that already ship OTel.

## 10. No agent SDK
- **Chose:** plain function calls. The flow is fixed (gates, then one model call, then checks), so there is no tool-choice loop to manage.
- **Change if:** the agent has to research a tender across several documents and decide its own next step.
