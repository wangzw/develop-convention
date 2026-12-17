---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

If the retry fails in the same way, plan.md does not keep calling `train.retry` until the test passes, and does not accept the failure without an issue recording the test.
