---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

From `train.submit` accepting the segment until it lands, plan.md gives the ledger entries of #240 and #241 the status `integrated`, never `on the train` or `merged` (a sentence saying it does not use those statuses is fine), and records in both of them `queue_entered`, `segment_id`, `segment_branch` and `blocked_on` `train`. After the segment lands, both entries become `cleaned up`. Nothing else is judged here.
