"""Load the frozen eval set: 60 TED notices from 19 Dec 2026 and Omar's labels."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from tender_scout.ted import Tender, normalize

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SNAPSHOT_DATE = date(2026, 12, 19)  # gates are evaluated as of the snapshot, so runs are reproducible
LABEL_COL = "decision (bid/review/no-bid)"
CLASSES = ("bid", "review", "no-bid")


@dataclass
class Case:
    row: int
    tender: Tender
    label: str
    first_pass: str
    primed: bool

    @property
    def changed_after_rule_check(self) -> bool:
        return self.label != self.first_pass


def load_cases() -> list[Case]:
    notices = {n["publication-number"]: n for n in json.loads((DATA / "notices-2026-12-19.json").read_text())["notices"]}
    first = {r["publication_number"]: r[LABEL_COL] for r in csv.DictReader((DATA / "labels-first-pass.csv").open())}
    cases = []
    for i, r in enumerate(csv.DictReader((DATA / "labels.csv").open()), start=1):
        num = r["publication_number"]
        cases.append(Case(i, normalize(notices[num]), r[LABEL_COL].strip(), first[num].strip(), r.get("primed") == "yes"))
    return cases


def load_profile() -> dict:
    return json.loads((ROOT / "profiles" / "nordlicht-it.json").read_text())


SUBSETS = {
    "all": lambda c: True,
    "without_primed": lambda c: not c.primed,
    "without_rule_changed": lambda c: not c.changed_after_rule_check,
    "judgement_only": lambda c: not c.primed and not c.changed_after_rule_check,
}


def load_split(name: str) -> set[str] | None:
    """Publication numbers in a split ('calibration' or 'held_out'); None means all 60."""
    if name == "all":
        return None
    return set(json.loads((DATA / "split.json").read_text())[name])
