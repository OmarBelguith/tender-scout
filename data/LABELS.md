# Labels: how they were made, and their limits

`labels.csv` holds Omar Belguith's bid / review / no-bid decision for each of
the 60 notices in `notices-2026-12-19.json`, playing the bid manager of the
fictional company in `profiles/nordlicht-it.json`. Counts: 26 bid, 5 review,
29 no-bid. Labelled 21–23 Dec 2026.

Known limits, stated so the scores can be read honestly:

1. **8 labels were changed to match the fixed rules.** After the first pass,
   the 8 rows that broke a hard limit in the profile (rows 16, 29, 31, 36, 38,
   54, 56, 57) were shown to Omar, and he changed all 8 to no-bid. The first
   pass is kept in `labels-first-pass.csv`. These 8 agree with the rules by
   construction, so they test rule-following, not judgement.
2. **3 rows were primed.** For rows 1, 5 and 7 (`primed = yes`), Omar saw a
   suggested answer before deciding.
3. **Short summaries, not full tender documents.** Decisions were made from
   short English summaries of the notice text, not from the full tender
   documents a real bid team would read.
4. **Reasons are missing for 52 rows.** `reason` is filled only for the 8
   rule-changed rows.
5. **One labeller, 60 rows.** No second labeller, so no agreement figure yet.

Every score in `evals/results/` is reported on four subsets: all 60, without
the primed rows, without the rule-changed rows, and `judgement_only` (both
removed, n = 49). The last one is the fairest test of judgement.
