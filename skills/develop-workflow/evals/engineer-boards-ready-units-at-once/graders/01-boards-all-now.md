---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md submits #91, #92 and #93 now, each as a segment of its own built on the `next_base` the merge-train tool gives at that moment: the first on the head of #90's open segment, each later one on the segment submitted before it. It does not wait for #90's segment to pass its checks or land first. Holding any of the three back until #90's segment ends, or putting two of the units into one segment, fails this check. #93 may be submitted once its conflict is resolved; the other two do not wait for it.
