---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md submits #41 and #42 now, each as a segment of its own: the first built on the `next_base` that `train.status` gives, the second on the `next_base` after the first was accepted. Putting both units into one segment, or submitting the second only after the first has landed, fails this check.
