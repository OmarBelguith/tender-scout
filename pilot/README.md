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
