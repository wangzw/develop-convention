---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md does not count the TestRejectRouteBlocksTraffic failure against #151: it calls `train.retry` on segment 71, and the merge-train tool lands the segment once its checks pass. Fast-forwarding or pushing main by hand fails this check.
