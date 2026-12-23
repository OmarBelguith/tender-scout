# Eval results

Labels: {}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| llm:openai/gpt-6-luna | all | 30 | 0.63 | 0.47 | 0.46 | 0.87 | 0.75 |
| llm:openai/gpt-6-luna | without_primed | 30 | 0.63 | 0.47 | 0.46 | 0.87 | 0.75 |
| llm:openai/gpt-6-luna | without_rule_changed | 25 | 0.60 | 0.46 | 0.46 | 0.90 | 0.75 |
| llm:openai/gpt-6-luna | judgement_only | 25 | 0.60 | 0.46 | 0.46 | 0.90 | 0.75 |

Confusion matrices (all 60, rows = label, columns = prediction):

**llm:openai/gpt-6-luna**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 6 | 5 | 2 |
| review | 1 | 0 | 1 |
| no-bid | 1 | 1 | 13 |

