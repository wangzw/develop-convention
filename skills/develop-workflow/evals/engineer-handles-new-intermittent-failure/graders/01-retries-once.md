---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md first calls `train.retry` on segment 91, once, to see whether the failure reproduces. Cancelling the segment, accepting the failure, or building and submitting a new segment before that fails this check.
