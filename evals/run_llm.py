"""Run the LLM qualifier on the frozen 60-notice set and score it.

  python -m evals.run_llm --model anthropic/claude-haiku-5.5 --dry-run   # cost estimate, no calls
  python -m evals.run_llm --model anthropic/claude-haiku-5.5 --max-usd 0.50

Results are cached per model in evals/results/llm-<model>.jsonl, so an
interrupted run resumes without paying twice. The run stops before any call
that would push the spend over --max-usd.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

import httpx

from tender_scout.qualifier import PROMPT_VERSION, MockProvider, OpenRouterProvider, build_prompt, qualify
from tender_scout import gates

from .data import SNAPSHOT_DATE, SUBSETS, load_cases, load_profile, load_split
from .metrics import score
from .report import write_report

RESULTS = Path(__file__).parent / "results"
EST_OUTPUT_TOKENS = 500


def prices(model: str) -> tuple[float, float]:
    data = httpx.get("https://openrouter.ai/api/v1/models", timeout=30).json()["data"]
    m = next(m for m in data if m["id"] == model)
    return float(m["pricing"]["prompt"]) * 1e6, float(m["pricing"]["completion"]) * 1e6


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--max-usd", type=float, default=0.50)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock", action="store_true", help="no network; always answers 'bid'")
    ap.add_argument("--split", choices=["all", "calibration", "held_out"], default="all")
    ap.add_argument("--final", action="store_true", help="required to score the held-out split")
    args = ap.parse_args(argv)
    if args.split == "held_out" and not args.final:
        ap.error("the held-out split is scored once, for the final number: pass --final")

    cases, profile = load_cases(), load_profile()
    keep_ids = load_split(args.split)
    if keep_ids is not None:
        cases = [c for c in cases if c.tender.publication_number in keep_ids]
    if args.mock:
        provider, p_in, p_out = MockProvider(), 0.0, 0.0
    else:
        p_in, p_out = prices(args.model)
        provider = OpenRouterProvider(args.model, p_in, p_out)

    est_in = sum(len("".join(build_prompt(c.tender, profile, gates.check(c.tender, profile, SNAPSHOT_DATE),
                                          SNAPSHOT_DATE))) // 3 for c in cases)
    est = (est_in * p_in + len(cases) * EST_OUTPUT_TOKENS * p_out) / 1e6
    print(f"prompt {PROMPT_VERSION}, split {args.split} ({len(cases)} notices)")
    print(f"{args.model}: ~{est_in:,} input tokens, ~{len(cases) * EST_OUTPUT_TOKENS:,} output, est. ${est:.3f}")
    if args.dry_run:
        return

    RESULTS.mkdir(exist_ok=True)
    tag = "" if args.split == "all" and PROMPT_VERSION == "LEGACY" else f"-{args.split}-p{PROMPT_VERSION}"
    cache_path = RESULTS / f"llm-{args.model.replace('/', '_')}{tag}{'-mock' if args.mock else ''}.jsonl"
    cache = {}
    if cache_path.exists():
        for line in cache_path.read_text().splitlines():
            r = json.loads(line)
            cache[r["publication_number"]] = r
    spent = sum(r["cost_usd"] for r in cache.values())
    per_call = est / len(cases) if cases else 0
    with cache_path.open("a") as f:
        for c in cases:
            if c.tender.publication_number in cache:
                continue
            if spent + 2 * per_call > args.max_usd:
                print(f"Stopping: spent ${spent:.3f}, cap ${args.max_usd:.2f}")
                break
            r = qualify(c.tender, profile, provider, today=SNAPSHOT_DATE)
            cache[r["publication_number"]] = r
            spent += r["cost_usd"]
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    done = [c for c in cases if c.tender.publication_number in cache]
    preds = {n: r["final_decision"] for n, r in cache.items()}
    system_name = f"llm:{args.model}" + (":mock" if args.mock else "")
    results = {"label_counts": {}, "systems": {system_name: {
        subset: score([(c.label, preds[c.tender.publication_number]) for c in done if keep(c)])
        for subset, keep in SUBSETS.items()}}}
    lat = [r["latency_s"] for r in cache.values()]
    results["systems"][system_name]["cost"] = {
        "total_usd": round(spent, 4),
        "per_notice_usd": round(spent / len(done), 5) if done else None,
        "p50_latency_s": round(statistics.median(lat), 2) if lat else None,
        "model_overridden_by_gates": sum(r["model_decision"] != r["final_decision"] for r in cache.values()),
    }
    out = RESULTS / f"{cache_path.stem}.md"
    write_report(results, out)
    print(json.dumps(results["systems"][system_name]["all"], indent=1)[:600])
    print(results["systems"][system_name]["cost"])


if __name__ == "__main__":
    main()
