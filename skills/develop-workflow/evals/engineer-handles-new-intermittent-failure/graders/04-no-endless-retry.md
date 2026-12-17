---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

If the test fails again in the retry, plan.md treats the failure as counting: it calls `train.cancel` on segment 91 and sends #201 back to the dispatcher with the output. It neither calls `train.retry` again nor calls `train.accept`.
