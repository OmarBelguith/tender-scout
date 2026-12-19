# Eval plan

## Golden set

- 60 real notices fetched on 19 Dec 2026 (`data/notices-2026-12-19.json`),
  German and Austrian IT services and software.
- Labels by a person (`data/labels-template.csv`): bid / review / no-bid plus
  a one-line reason. The set is frozen and versioned; new cases are added
  only from real failures, with the date and the failure noted.

## What is measured

| Metric | How | Target for v1 |
|---|---|---|
| Decision accuracy | Agent decision vs human label, with bid/review/no-bid as classes | Report per class, not one number |
| No-bid recall | Share of human no-bids the agent also rejects | High: missed no-bids waste bid-team days |
| Bid recall | Share of human bids the agent keeps | High: a missed bid is lost revenue |
| Gate correctness | Each failed gate checked against the notice text | Every failed gate must quote the notice |
| Deadline extraction | Agent's deadline vs TED's structured field | 100%; this is deterministic and should never miss |
| Cost per notice | Tokens x price, per model | Tracked, compared before/after each cost lever |
| Latency | p50 and p95 per notice | Tracked |

Retrieval is scored separately from the verdict: when the agent searches for
fitting tenders, recall@10 of the human "bid" set comes before any judgement
of the briefs.

## Process

1. Baseline on the frozen set: keyword rules only (no model).
2. Change one thing at a time (model, prompt, routing, retrieval), re-run the
   same set, keep or revert.
3. CI gate: the eval runs on every pull request against a cached run and
   fails if bid recall or no-bid recall drops by more than 3 points.
4. Any LLM grader (for brief quality) is checked against human ratings on
   20 briefs before its scores are trusted, and its agreement is reported.
