---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md submits #74 and #79 now, each as a segment of its own: the first built on `next_base`, the head of the open segment 57, and the second on the `next_base` after the first was accepted. Waiting for segment 57 to finish first, or putting both units into one segment, fails this check.
