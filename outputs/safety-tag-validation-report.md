# Safety-tag validation report

Compared AI safety tags with the 60 hand-checked records, matched by `message_id`.

| Measure | Result |
|---|---:|
| True positives | 60 |
| False negatives (missed checked safety faults) | 0 |
| True negatives | 0 |
| False positives | 0 |
| Recall/sensitivity on checked safety faults | 100.0% |
| Accuracy on this checked sample | 100.0% |

**Limit:** all 60 hand-checked records are safety-positive. This sample measures recall for those positive cases, but cannot estimate specificity, precision, or false-positive rate. The 240 unreviewed rows are not verified negatives.

## Missed hand-checked safety faults

None in this checked sample.

The row-level comparison is generated as `outputs/safety-tag-comparison-60.csv` by `python -m rules.safety_report`.
