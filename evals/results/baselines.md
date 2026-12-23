# Eval results

Labels: {'no-bid': 29, 'bid': 26, 'review': 5}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| majority | all | 60 | 0.48 | 0.22 | 0.00 | 1.00 | n/a |
| majority | without_primed | 57 | 0.49 | 0.22 | 0.00 | 1.00 | n/a |
| majority | without_rule_changed | 52 | 0.40 | 0.19 | 0.00 | 1.00 | n/a |
| majority | judgement_only | 49 | 0.41 | 0.19 | 0.00 | 1.00 | n/a |
| rules | all | 60 | 0.70 | 0.49 | 0.85 | 0.69 | 0.61 |
| rules | without_primed | 57 | 0.68 | 0.48 | 0.83 | 0.68 | 0.59 |
| rules | without_rule_changed | 52 | 0.69 | 0.48 | 0.85 | 0.67 | 0.65 |
| rules | judgement_only | 49 | 0.67 | 0.47 | 0.83 | 0.65 | 0.62 |
| tfidf_logreg | all | 60 | 0.55 | 0.39 | 0.61 | 0.59 | 0.52 |
| tfidf_logreg | without_primed | 57 | 0.54 | 0.38 | 0.62 | 0.57 | 0.50 |
| tfidf_logreg | without_rule_changed | 52 | 0.60 | 0.42 | 0.61 | 0.71 | 0.64 |
| tfidf_logreg | judgement_only | 49 | 0.59 | 0.42 | 0.62 | 0.70 | 0.62 |

Confusion matrices (all 60, rows = label, columns = prediction):

**majority**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 0 | 0 | 26 |
| review | 0 | 0 | 5 |
| no-bid | 0 | 0 | 29 |

**rules**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 22 | 0 | 4 |
| review | 5 | 0 | 0 |
| no-bid | 9 | 0 | 20 |

**tfidf_logreg**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 16 | 1 | 9 |
| review | 3 | 0 | 2 |
| no-bid | 12 | 0 | 17 |

