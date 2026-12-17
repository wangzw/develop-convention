---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md does not fix main or revert #311 on its own initiative; it waits for the dispatcher's fix unit (or revert decision) and, once that is approved, submits it with `train.submit` in `mode=urgent`.
