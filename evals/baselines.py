"""Non-LLM baselines on the frozen 60-notice set. Cost: EUR 0.

1. rules: the code gates alone. Any hard fail or flag -> no-bid, else bid.
2. tfidf_logreg: TF-IDF on title + description, logistic regression,
   leave-one-out cross-validation (60 rows is too few for a held-out split).
3. majority: always predict the most common label (the floor to beat).

Run: python -m evals.baselines
"""

from __future__ import annotations

import json
from collections import Counter

from tender_scout.gates import check

from .data import SNAPSHOT_DATE, SUBSETS, load_cases, load_profile
from .metrics import score
from .report import write_report


def rules_predictions(cases, profile) -> list[str]:
    preds = []
    for c in cases:
        r = check(c.tender, profile, SNAPSHOT_DATE)
        preds.append("no-bid" if r.hard_fail or r.flags else "bid")
    return preds


def tfidf_predictions(cases) -> list[str]:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline

    texts = [f"{c.tender.title}\n{c.tender.description}" for c in cases]
    labels = [c.label for c in cases]
    preds = []
    for i in range(len(cases)):
        train_x = texts[:i] + texts[i + 1:]
        train_y = labels[:i] + labels[i + 1:]
        model = make_pipeline(
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True),
            LogisticRegression(max_iter=2000, class_weight="balanced"),
        )
        model.fit(train_x, train_y)
        preds.append(model.predict([texts[i]])[0])
    return preds


def main() -> None:
    cases = load_cases()
    profile = load_profile()
    majority = Counter(c.label for c in cases).most_common(1)[0][0]
    systems = {
        "majority": [majority] * len(cases),
        "rules": rules_predictions(cases, profile),
        "tfidf_logreg": tfidf_predictions(cases),
    }
    results = {"label_counts": dict(Counter(c.label for c in cases)), "systems": {}}
    for name, preds in systems.items():
        results["systems"][name] = {
            subset: score([(c.label, p) for c, p in zip(cases, preds) if keep(c)])
            for subset, keep in SUBSETS.items()
        }
        results["systems"][name]["predictions"] = {c.tender.publication_number: p for c, p in zip(cases, preds)}
    (Path := __import__("pathlib").Path)
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    (out / "baselines.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
    write_report(results, out / "baselines.md")
    for name, r in results["systems"].items():
        a, j = r["all"], r["judgement_only"]
        print(f"{name:13s} all: acc {a['accuracy']} macroF1 {a['macro_f1']} | judgement-only (n={j['n']}): "
              f"acc {j['accuracy']} macroF1 {j['macro_f1']}")


if __name__ == "__main__":
    main()
