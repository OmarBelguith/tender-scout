"""Cost-savings model for the Tender Scout pilot.

Prints two scenarios from pilot/roi-assumptions.json and tags every input
as measured, sourced or assumption, so a reader can see what is proven.

  python -m pilot.roi            # markdown table to stdout
"""

from __future__ import annotations

import json
from pathlib import Path

ASSUMPTIONS = Path(__file__).with_name("roi-assumptions.json")


def load(path: Path = ASSUMPTIONS) -> dict[str, dict]:
    data = json.loads(path.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def scenarios(a: dict[str, dict]) -> dict[str, dict[str, float]]:
    v = {k: x["value"] for k, x in a.items()}
    n, rate = v["notices_per_month"], v["labour_cost_eur_per_hour"]
    manual_h = n * v["minutes_to_triage_a_notice"] / 60
    running = v["hosting_eur_per_month"] + n * v["llm_cost_usd_per_notice"]  # USD ~ EUR at this size
    # A: only notices failing a hard gate are skipped; everything else is read as before.
    a_h = n * (1 - v["hard_gate_share"]) * v["minutes_to_triage_a_notice"] / 60
    # B: as A, and the remaining notices take less time because the tool pre-digests them.
    b_h = n * (1 - v["hard_gate_share"]) * v["minutes_with_tool"] / 60
    out = {}
    for name, hours in (("A: hard gates only (measured inputs + one assumption)", a_h),
                        ("B: A + faster reading with the tool (two assumptions)", b_h)):
        saved_h = manual_h - hours
        out[name] = {"hours_before": manual_h, "hours_after": hours, "hours_saved": saved_h,
                     "eur_saved": saved_h * rate, "running_eur": running,
                     "net_eur": saved_h * rate - running}
    return out


def break_even_minutes(a: dict[str, dict]) -> float:
    """Minutes per notice at which scenario A just pays for its running cost."""
    v = {k: x["value"] for k, x in a.items()}
    running = v["hosting_eur_per_month"] + v["notices_per_month"] * v["llm_cost_usd_per_notice"]
    skipped = v["notices_per_month"] * v["hard_gate_share"]
    return running / v["labour_cost_eur_per_hour"] * 60 / skipped


def to_markdown(a: dict[str, dict]) -> str:
    lines = ["| Scenario | Hours/month before | After | Saved | Saved (EUR) | Running cost (EUR) | Net (EUR/month) |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for name, s in scenarios(a).items():
        lines.append(f"| {name} | {s['hours_before']:.0f} | {s['hours_after']:.0f} | {s['hours_saved']:.0f} | "
                     f"{s['eur_saved']:,.0f} | {s['running_eur']:,.0f} | {s['net_eur']:,.0f} |")
    lines += ["", f"Scenario A breaks even if triaging one notice takes at least "
              f"{break_even_minutes(a):.1f} minutes.", "", "| Input | Value | Kind | Source |", "|---|---:|---|---|"]
    for k, x in a.items():
        lines.append(f"| {k} | {x['value']} {x['unit']} | {x['kind']} | {x['source']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(to_markdown(load()))
