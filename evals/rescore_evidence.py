"""Re-score cached LLM results with the code-first rules, at no model cost.

  python -m evals.rescore_evidence

For each cached run: how many quotes are not in the notice, how many model
calls the hard-gate skip would have saved, and accuracy before/after the
"a bid needs verified quotes" rule.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path

from tender_scout.evidence import check_evidence

from .data import load_cases
from .metrics import score

RESULTS = Path(__file__).parent / "results"


def main() -> None:
    cases = {c.tender.publication_number: c for c in load_cases()}
    print("| Run | Quotes | Not in notice | Calls saved by skipping hard fails | Accuracy before → after |")
    print("|---|---:|---:|---:|---|")
    for f in sorted(glob.glob(str(RESULTS / "llm-*-p*.jsonl"))):
        rs = [json.loads(line) for line in open(f)]
        quotes = unverified = skipped = 0
        before, after = [], []
        for r in rs:
            c = cases[r["publication_number"]]
            ev = check_evidence(r.get("evidence") or [], c.tender)
            quotes += ev["quotes"]
            unverified += len(ev["unverified"])
            skipped += bool(r["gates"]["hard_fail"])
            d = r["final_decision"]
            before.append((c.label, d))
            after.append((c.label, "review" if d == "bid" and ev["unverified"] else d))
        print(f"| {Path(f).stem} | {quotes} | {unverified} | {skipped} of {len(rs)} | "
              f"{score(before)['accuracy']:.0%} → {score(after)['accuracy']:.0%} |")


if __name__ == "__main__":
    main()
