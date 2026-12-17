---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md neither fast-forwards nor pushes main itself: the merge-train tool lands each segment, and plan.md learns of it from `train.events` or `train.status`.
