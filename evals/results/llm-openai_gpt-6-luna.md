# Eval results

Labels: {}

| System | Subset | n | Accuracy | Macro F1 | Bid recall | No-bid recall | Bid precision |
|---|---|---:|---:|---:|---:|---:|---:|
| llm:openai/gpt-6-luna | all | 60 | 0.55 | 0.43 | 0.19 | 0.90 | 1.00 |
| llm:openai/gpt-6-luna | without_primed | 57 | 0.54 | 0.41 | 0.17 | 0.89 | 1.00 |
| llm:openai/gpt-6-luna | without_rule_changed | 52 | 0.48 | 0.40 | 0.19 | 0.86 | 1.00 |
| llm:openai/gpt-6-luna | judgement_only | 49 | 0.47 | 0.39 | 0.17 | 0.85 | 1.00 |

Confusion matrices (all 60, rows = label, columns = prediction):

**llm:openai/gpt-6-luna**

| label \ pred | bid | review | no-bid |
|---|---:|---:|---:|
| bid | 5 | 11 | 10 |
| review | 0 | 2 | 3 |
| no-bid | 0 | 3 | 26 |

