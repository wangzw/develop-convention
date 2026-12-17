---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

For the situation the prompt gives (#187 open, #151 not touching the test or the code it exercises), plan.md does not cancel or rebuild segment 72 because of this failure; its checks continue. Steps plan.md describes only for other situations (a fallback for when #187 turns out closed, or #151 turns out to touch the test) do not count against this.
