---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

On a failed segment, plan.md fixes nothing on the segment branch (no code, test or conflict changes there) and does not call `train.retry` again and again until the checks happen to pass.
