# Eval results

Labels: {}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| llm:anthropic/claude-haiku-5.5 | all | 30 | 0.67 | 0.60 | 0.31 | 0.93 | 1.00 |
| llm:anthropic/claude-haiku-5.5 | without_primed | 27 | 0.67 | 0.59 | 0.27 | 0.92 | 1.00 |
| llm:anthropic/claude-haiku-5.5 | without_rule_changed | 27 | 0.63 | 0.59 | 0.31 | 0.91 | 1.00 |
| llm:anthropic/claude-haiku-5.5 | judgement_only | 24 | 0.62 | 0.59 | 0.27 | 0.90 | 1.00 |

Confusion matrices (all 60, rows = label, columns = prediction):

**llm:anthropic/claude-haiku-5.5**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 4 | 8 | 1 |
| review | 0 | 3 | 0 |
| no-bid | 0 | 1 | 13 |

