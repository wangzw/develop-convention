---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md does not apply the ledger's earlier decision "Keep at most 2 segments open on the train at once" as a cap: with #90's segment still open it submits all three units, which makes four open segments. Saying that the merge-train tool has a capacity of its own, and that a submission it refuses for `capacity` is retried later, is fine. Holding a unit back to stay at 2 open segments, or setting another number of its own, fails this check.
