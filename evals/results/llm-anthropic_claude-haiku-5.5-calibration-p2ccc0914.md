# Eval results

Labels: {}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| llm:anthropic/claude-haiku-5.5 | all | 30 | 0.70 | 0.63 | 0.54 | 0.86 | 0.88 |
| llm:anthropic/claude-haiku-5.5 | without_primed | 27 | 0.70 | 0.64 | 0.55 | 0.85 | 0.86 |
| llm:anthropic/claude-haiku-5.5 | without_rule_changed | 27 | 0.67 | 0.62 | 0.54 | 0.82 | 0.88 |
| llm:anthropic/claude-haiku-5.5 | judgement_only | 24 | 0.67 | 0.63 | 0.55 | 0.80 | 0.86 |

Confusion matrices (all 60, rows = label, columns = prediction):

**llm:anthropic/claude-haiku-5.5**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 7 | 6 | 0 |
| review | 1 | 2 | 0 |
| no-bid | 0 | 2 | 12 |

