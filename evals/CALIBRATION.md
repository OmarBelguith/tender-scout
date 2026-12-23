# Calibration round 1 (23 Dec 2026)

**Question.** In round 0, both LLMs were much stricter than the labeller
(bid recall 19%). Can a better fit rubric in the skill close that gap without
overfitting 60 examples?

**Method.**
1. Froze a 30/30 split, stratified by label with a fixed seed, in
   `data/split.json`, and committed it before changing any prompt.
2. Changed only `skills/qualify-tender/SKILL.md`, judged on the calibration
   half with Claude Haiku 5.5. There were two rounds:
   - `p34cf7280`: decide from the *main work* of the contract (IT services
     the company can staff = bid, even outside the listed strengths). Review
     is for named specialist cases only; resale, construction and telecoms
     are no-bid.
   - `p2ccc0914`: delivering a software/SaaS product counts as bid, and
     review is not a default. A flag term that only describes the buyer's
     existing systems ("currently uses SAP") is cleared.
3. Stopped tuning there and scored the held-out half **once** with both
   models (`--split held_out --final`).

**Results (accuracy / macro F1 / bid recall).**

| System | Calibration (30) | Held-out (30) |
|---|---|---|
| Rules only | 73% / 0.52 / 92% | **67%** / 0.46 / 77% |
| TF-IDF + logistic regression (LOO) | 63% / 0.45 / 69% | 47% / 0.32 / 54% |
| Haiku 5.5, old rubric | 53% / 0.39 / 23% | 60% / 0.46 / 15% |
| Haiku 5.5, new rubric | 70% / 0.63 / 54% | 63% / 0.46 / 39% |
| GPT-6 Luna, old rubric | 53% / 0.45 / 31% | 57% / 0.39 / 8% |
| GPT-6 Luna, new rubric | not tuned on | 63% / 0.47 / 46% |

**Reading it honestly.**
- The new rubric helps on unseen tenders. Held-out bid recall went from
  15% to 39% (Haiku) and from 8% to 46% (Luna), and accuracy rose 3–6 points.
- Part of the calibration gain was overfitting. Haiku went from 53% to 70%
  on the tuning half, but only from 60% to 63% on the held-out half.
- The rules still win on held-out accuracy (67%). With 30 rows, one row is
  3.3 points, so 63% vs 67% is one or two tenders, not a real difference.
- The held-out half has no primed rows and 5 rule-changed rows. Those 5
  agree with the rules by construction, which flatters the rules. On
  judgement-only rows (n=25): Haiku 56%, Luna 60%.

**Spend.** Round 1: $0.07 (two calibration runs and two held-out runs).
Round 0 plus round 1: about $0.16.

**Next.** More labels before more prompt work: 30 held-out rows can't
separate 63% from 67%. A second labeller on 20 rows would also give an
agreement ceiling.
