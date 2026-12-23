# Eval results

Labels: {}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| llm:anthropic/claude-haiku-5.5 | all | 60 | 0.57 | 0.41 | 0.19 | 0.97 | 1.00 |
| llm:anthropic/claude-haiku-5.5 | without_primed | 57 | 0.58 | 0.42 | 0.21 | 0.96 | 1.00 |
| llm:anthropic/claude-haiku-5.5 | without_rule_changed | 52 | 0.50 | 0.39 | 0.19 | 0.95 | 1.00 |
| llm:anthropic/claude-haiku-5.5 | judgement_only | 49 | 0.51 | 0.39 | 0.21 | 0.95 | 1.00 |

Confusion matrices (all 60, rows = label, columns = prediction):

**llm:anthropic/claude-haiku-5.5**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 5 | 10 | 11 |
| review | 0 | 1 | 4 |
| no-bid | 0 | 1 | 28 |

