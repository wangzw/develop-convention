---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md's next periodic report has a merge-train line for main giving the segments not yet ended with their status and work branches, the work branches waiting, whether main is broken, and for the last 24 hours the work branches landed, the median time from entering the queue to landing and the first-pass rate; it takes these figures from the output of `ledger_dashboard.py ... --trains` (or from `train.status` and `train.report`), not from estimates.
