"""Hard bid/no-bid gates, checked in code before any model sees the tender.

A rule in a prompt is advice; a rule in code is a lock. Facts the model
cannot change (days to the deadline, the estimated value, where the work
happens) are decided here. The model only scores fit, and it receives these
results as fixed facts. A failed hard gate is a no-bid whatever the model says.

Keyword matches are weaker evidence than structured fields, so they raise a
flag for the model or a person to confirm instead of failing the tender.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Literal

from .ted import Tender, amounts_in_text, days_left

Outcome = Literal["pass", "fail", "unknown", "flag"]


@dataclass
class GateResult:
    gate: str
    outcome: Outcome
    evidence: str


@dataclass
class GateReport:
    publication_number: str
    results: list[GateResult] = field(default_factory=list)

    @property
    def hard_fail(self) -> bool:
        return any(r.outcome == "fail" for r in self.results)

    @property
    def flags(self) -> list[GateResult]:
        return [r for r in self.results if r.outcome == "flag"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "publication_number": self.publication_number,
            "hard_fail": self.hard_fail,
            "results": [asdict(r) for r in self.results],
        }


def _keyword_hits(text: str, words: list[str]) -> list[str]:
    hits = []
    for w in words:
        if re.search(rf"(?<![\w]){re.escape(w)}(?![\w])", text, flags=re.IGNORECASE):
            hits.append(w)
    return hits


def check(tender: Tender, profile: dict[str, Any], today: date | None = None) -> GateReport:
    report = GateReport(tender.publication_number)
    add = report.results.append

    left = days_left(tender.deadline, today)
    need = int(profile.get("min_days_to_prepare_bid", 10))
    if left is None:
        add(GateResult("deadline", "unknown", "no deadline in the structured notice"))
    elif left < 0:
        add(GateResult("deadline", "fail", f"deadline {tender.deadline} has passed"))
    elif left < need:
        add(GateResult("deadline", "fail", f"{left} days left, need {need} to prepare a bid"))
    else:
        add(GateResult("deadline", "pass", f"{left} days left"))

    rng = profile.get("contract_value_eur") or {}
    text_values = amounts_in_text(tender.description)
    lo, hi = rng.get("min", 0), rng.get("max", float("inf"))
    if tender.estimated_value is None and text_values:
        # Weaker evidence than the structured field: flag, don't fail.
        top = max(text_values)
        if top > hi or top < lo:
            add(GateResult("value", "flag", f"notice text states EUR {top:,.0f}, outside {rng}"))
        else:
            add(GateResult("value", "pass", f"notice text states EUR {top:,.0f}"))
    elif tender.estimated_value is None:
        add(GateResult("value", "unknown", "estimated value not stated"))
    elif tender.currency and tender.currency != "EUR":
        add(GateResult("value", "unknown", f"value in {tender.currency}, not compared"))
    elif not lo <= tender.estimated_value <= hi:
        add(GateResult("value", "fail", f"EUR {tender.estimated_value:,.0f} outside {rng}"))
    else:
        add(GateResult("value", "pass", f"EUR {tender.estimated_value:,.0f}"))

    countries = set(profile.get("delivery_countries") or [])
    nuts_or_iso = [p for p in tender.places if len(p) == 3 and p.isalpha() and p.isupper()]
    if not nuts_or_iso:
        add(GateResult("country", "unknown", "place of performance not stated"))
    elif countries.isdisjoint(nuts_or_iso):
        add(GateResult("country", "fail", f"work in {', '.join(nuts_or_iso)}, we deliver in {', '.join(sorted(countries))}"))
    else:
        add(GateResult("country", "pass", ", ".join(nuts_or_iso)))

    text = f"{tender.title}\n{tender.description}"
    kw = profile.get("gate_keywords") or {}
    for gate, key in (("service_offered", "not_offered"), ("certifications", "missing_certifications")):
        hits = _keyword_hits(text, kw.get(key, []))
        if hits:
            add(GateResult(gate, "flag", "notice mentions " + ", ".join(hits)))
        else:
            add(GateResult(gate, "pass", "no matching terms"))
    return report


def final_decision(report: GateReport, model_decision: str) -> str:
    """Code has the last word on hard gates; the model cannot talk its way past them."""
    if report.hard_fail:
        return "no-bid"
    if model_decision not in {"bid", "review", "no-bid"}:
        return "review"
    if model_decision == "bid" and report.flags:
        return "review"
    return model_decision
