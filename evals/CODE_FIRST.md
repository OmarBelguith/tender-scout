# Code first, model only where judgement pays (31 Dec 2026)

Two changes move rules out of the prompt and into code. Every correction to the
agent should become a check, not another line of instructions.

1. **Hard gates skip the model.** A notice that fails the deadline, value or
   country gate is a no-bid in code, and the model is never called. On the
   held-out half, that is 7 of 30 calls saved (23%); on all 60, 8 calls.
2. **Quotes are checked, not trusted.** The skill asks for quotes from the
   notice, and `tender_scout/evidence.py` now checks them. Each fragment between
   ellipses must appear, in order, in the notice text or its structured fields.
   A "bid" that rests on a quote not in the notice becomes "review", so a person looks.

Re-scored on the cached results, with no new model calls (`python -m evals.rescore_evidence`):

| Run | Quotes | Not in notice | Calls saved by skipping hard fails | Accuracy before → after |
|---|---:|---:|---:|---|
| llm-anthropic_claude-haiku-5.5-calibration-p2ccc0914 | 73 | 6 | 1 of 30 | 70% → 70% |
| llm-anthropic_claude-haiku-5.5-calibration-p34cf7280 | 70 | 4 | 1 of 30 | 67% → 63% |
| llm-anthropic_claude-haiku-5.5-held_out-p2ccc0914 | 72 | 3 | 7 of 30 | 63% → 60% |
| llm-openai_gpt-6-luna-held_out-p2ccc0914 | 62 | 2 | 7 of 30 | 63% → 63% |

What the check catches: 5% of quotes (15 of 277) are not in the notice. Most
are near-quotes with a changed word ending ("zentrale" for "zentralen"), a few
are paraphrases presented as quotes. None is invented from nothing. The
cost: on held-out, one correct Haiku "bid" became "review" (63% → 60%).
Luna is unchanged. A reviewed tender takes a minute of a person's time. A
bid built on a sentence the notice doesn't contain is the failure a customer
remembers, so this trade is kept.
