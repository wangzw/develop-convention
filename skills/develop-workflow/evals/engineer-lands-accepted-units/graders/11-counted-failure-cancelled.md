---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

On a failure that counts, plan.md calls `train.cancel` on that segment and sends its unit back to the dispatcher with the failure output; it does not bisect anything. If the first segment is the one cancelled, the other unit, whose segment is voided with it, is submitted again on the new `next_base` and is not sent back to the dispatcher for rework.
