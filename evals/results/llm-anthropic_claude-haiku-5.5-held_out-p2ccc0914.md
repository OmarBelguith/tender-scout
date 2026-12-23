# Eval results

Labels: {}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| llm:anthropic/claude-haiku-5.5 | all | 30 | 0.63 | 0.46 | 0.39 | 0.93 | 0.71 |
| llm:anthropic/claude-haiku-5.5 | without_primed | 30 | 0.63 | 0.46 | 0.39 | 0.93 | 0.71 |
| llm:anthropic/claude-haiku-5.5 | without_rule_changed | 25 | 0.56 | 0.44 | 0.39 | 0.90 | 0.71 |
| llm:anthropic/claude-haiku-5.5 | judgement_only | 25 | 0.56 | 0.44 | 0.39 | 0.90 | 0.71 |

Confusion matrices (all 60, rows = label, columns = prediction):

**llm:anthropic/claude-haiku-5.5**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 5 | 6 | 2 |
| review | 1 | 0 | 1 |
| no-bid | 1 | 0 | 14 |

