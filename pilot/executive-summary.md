# Tender Scout: one-page summary for Nordlicht IT (fictional)

**The problem.** About 595 new IT tenders per month are published on TED for
Germany and Austria (measured, Nov 2026). Someone reads each one to decide
whether to bid. That is roughly 99 hours a month at 10 minutes per notice
(an assumption we will measure in week 1).

**What it does.** Tender Scout pulls the notices, checks each against your hard
limits in code (deadline, contract value, country), flags services and
certificates you lack, and drafts a bid / review / no-bid call with quotes
from the notice. A person makes every final decision. It sends nothing outside
your network.

**What we know so far** (60 real notices, one bid manager's labels):

- The code rules alone matched the bid manager on 70% of notices. All 8
  notices they auto-rejected were labelled no-bid. Only 4 of those labels are
  independent, though: the other 4 were changed to no-bid after the bid
  manager was shown the rules. Week 1 of the pilot re-checks this.
- After calibration, the AI layer matched 63% on unseen notices, while the rules
  matched 67%. The AI is cautious: when it says "bid", it is usually right, but it
  passes over some notices the bid manager would bid on. We therefore use it
  to explain, not to auto-reject.
- Running cost: under EUR 1 a month for the AI calls (measured $0.00066 per
  notice), plus hosting (assumed EUR 20).

**What it is worth** (`python -m pilot.roi`):

| Scenario | Hours saved / month | Net value / month |
|---|---:|---:|
| A. Only auto-reject hard-gate failures | 13 | EUR 751 |
| B. A, and reading the rest takes 5 instead of 10 minutes | 56 | EUR 3,266 |

Scenario A uses measured inputs except reading time. Scenario B adds a
second assumption, that reading time halves, which the pilot tests. Labour is valued at EUR 58.50/hour
(German IT sector labour cost, 2025, Destatis estimate). One avoided bad bid
is worth about EUR 900–1,600 in bid cost (IfM Bonn 2024, construction SMEs),
which is not counted above.

**The ask.** A 4-week pilot with one bid manager:

1. Week 1: time 20 manual triages, and replace our assumptions with your numbers.
2. Weeks 2–3: the bid manager uses Tender Scout daily; we log every
   disagreement.
3. Week 4: pass [the acceptance checklist](uat-checklist.md), then decide go /
   no-go on the measured savings.

**Risks we track.** A real bid gets auto-rejected (target 0, checked every
week). A TED outage or format change (the tool flags it, see the
[runbook](runbook.md)). Over-trust in the AI's call (it never auto-rejects
on its own).
