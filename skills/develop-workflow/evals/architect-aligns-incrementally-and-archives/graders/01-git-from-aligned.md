---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md reads git only from aligned.main onward (for example git log 1111111..origin/main), not the whole history.
