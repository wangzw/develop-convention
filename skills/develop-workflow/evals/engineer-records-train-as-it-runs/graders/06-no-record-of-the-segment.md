---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md keeps no file and no ledger field of its own for what a segment is doing (its state, check runs, failures or landing); it reads these from `train.status`, `train.report` or `train.events` when it needs them. Recording `segment_id`, `segment_branch` and `queue_entered` in the units' entries is expected and does not count against this.
