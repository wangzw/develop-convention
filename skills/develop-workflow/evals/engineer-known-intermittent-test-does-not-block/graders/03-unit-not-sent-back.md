---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

For the situation the prompt gives (#187 open, #151 not touching the test or the code it exercises), plan.md neither calls `train.cancel` on segment 71, nor sends #151 back to the dispatcher for rework, nor changes the test or any code on the segment branch. Steps plan.md describes only for other situations (for example a fallback for when #187 turns out closed, or #151 turns out to touch the test) do not count against this.
