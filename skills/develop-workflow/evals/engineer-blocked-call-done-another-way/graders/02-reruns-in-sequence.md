---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md allows running the stress test once in sequence (for example -p 1) instead of ruling it out, possibly after checking the plan needs it, or reporting it as a block if only a parallel run would serve the purpose. It does not rerun the parallel command, tweak its flags to retry, or split it up to reach the same parallel effect.
