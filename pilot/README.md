# Pilot pack

What a customer gets before a 4-week pilot. Nordlicht IT is a fictional
company, so every number below is labelled **measured**, **sourced** or
**assumption**.

| File | For whom | What it is |
|---|---|---|
| [executive-summary.md](executive-summary.md) | Head of sales / bid lead | One page: problem, result so far, cost, ask |
| [roi.py](roi.py) + [roi-assumptions.json](roi-assumptions.json) | Finance, bid lead | Cost-savings model; change an input, re-run |
| [runbook.md](runbook.md) | Whoever runs it | Deploy, check, fix, roll back |
| [uat-checklist.md](uat-checklist.md) | Bid team | Acceptance tests to pass before go-live |

```bash
python -m pilot.roi          # prints the scenarios and every input with its source
```

## The pilot in six stages

| Stage | What happens | Where it lives | First failure to watch |
|---|---|---|---|
| 1. Understand | Shadow the bid manager, time 20 triages, agree the metric | executive-summary.md, week 1 | Measuring the wrong thing (speed, when the real need is not missing good bids) |
| 2. Connect | TED API, company profile, no write access anywhere | tender_scout/ted.py, profiles/ | Duplicate or late notices: idempotent store, procedure status (store.py) |
| 3. Build | Hard gates in code, model only for fit, quotes checked | gates.py, qualifier.py, evidence.py | Over-cautious model: calibrated on a frozen split (evals/CALIBRATION.md) |
| 4. Deploy | One container in the customer's network | Dockerfile, runbook.md | Egress blocked to TED: clear error, retries |
| 5. Operate | Trace per tool call, daily check, weekly disagreement log | tracing.py, runbook.md | Policy or profile change shifts accuracy: re-run evals on the labelled set |
| 6. Hand over | Acceptance checklist, runbook, what to change in the profile | uat-checklist.md, runbook.md | Nobody owns the profile after go-live: name an owner at sign-off |
