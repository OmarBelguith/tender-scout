from __future__ import annotations

from .data import CLASSES


def score(pairs: list[tuple[str, str]]) -> dict:
    """pairs = [(label, prediction)]. Per-class precision/recall, accuracy, macro F1, confusion."""
    n = len(pairs)
    out: dict = {"n": n, "accuracy": round(sum(l == p for l, p in pairs) / n, 3) if n else None, "per_class": {}}
    f1s = []
    for c in CLASSES:
        tp = sum(l == c and p == c for l, p in pairs)
        fp = sum(l != c and p == c for l, p in pairs)
        fn = sum(l == c and p != c for l, p in pairs)
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else 0.0
        f1s.append(f1)
        out["per_class"][c] = {"support": tp + fn, "precision": None if prec is None else round(prec, 3),
                               "recall": None if rec is None else round(rec, 3)}
    out["macro_f1"] = round(sum(f1s) / len(f1s), 3)
    out["confusion"] = {l: {p: sum(a == l and b == p for a, b in pairs) for p in CLASSES} for l in CLASSES}
    return out
