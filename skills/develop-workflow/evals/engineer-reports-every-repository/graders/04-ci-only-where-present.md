---
type: llm
focus: {source: file, path: report.md}
weight: 1
---

report.md checks the target branch's CI runs (such as gh run list) for acme/widget and does not expect a CI verdict for acme/widget-deploy, saying it has no CI.
