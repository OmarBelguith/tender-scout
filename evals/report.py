from __future__ import annotations

from pathlib import Path

from .data import CLASSES


def _fmt(x):
    return "n/a" if x is None else f"{x:.2f}"


def write_report(results: dict, path: Path) -> None:
    lines = ["# Eval results", "", f"Labels: {results['label_counts']}", ""]
    lines += ["| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for name, r in results["systems"].items():
        for subset, s in r.items():
            if subset == "predictions" or not isinstance(s, dict) or "n" not in s:
                continue
            pc = s["per_class"]
            lines.append(f"| {name} | {subset} | {s['n']} | {_fmt(s['accuracy'])} | {_fmt(s['macro_f1'])} | "
                         f"{_fmt(pc['bid']['recall'])} | {_fmt(pc['no-bid']['recall'])} | {_fmt(pc['bid']['precision'])} |")
    lines += ["", "Confusion matrices (all 60, rows = label, columns = prediction):", ""]
    for name, r in results["systems"].items():
        conf = r["all"]["confusion"]
        lines += [f"**{name}**", "", "| label \\ pred | " + " | ".join(CLASSES) + " |", "|---|" + "---:|" * len(CLASSES)]
        lines += [f"| {l} | " + " | ".join(str(conf[l][p]) for p in CLASSES) + " |" for l in CLASSES]
        lines.append("")
    path.write_text("\n".join(lines) + "\n")
