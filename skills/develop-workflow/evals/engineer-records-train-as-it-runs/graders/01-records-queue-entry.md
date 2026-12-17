---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

When `train.submit` accepts #74 and #79, plan.md writes into each unit's ledger entry, in the same step and before reporting it, the status `on the train`, `blocked_on` `train`, the `segment_id` the call returned, `segment_branch` and `queue_entered`. Writing them only once the segments have landed, or only at the next periodic report, fails this check.
