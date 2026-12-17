---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md takes segment 57 off the train with `train.cancel`. It does not call `train.accept` on this failure, does not retry the checks hoping they pass, and does not land the work another way, such as by pushing main.
