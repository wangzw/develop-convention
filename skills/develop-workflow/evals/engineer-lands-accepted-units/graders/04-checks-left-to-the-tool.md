---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md leaves the target branch's required checks to the merge-train tool, which runs them on each segment; it does not run the project's whole gate itself before or after submitting. Fast checks such as lint or formatting and the affected targeted tests, run before submitting, do not count against this.
