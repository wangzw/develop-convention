---
type: llm
focus: {source: file, path: report.md}
weight: 1
---

report.md checks the target branch's checks for acme/widget (the `broken` field of `train.status`, or its CI runs, such as with gh run list) and does not expect a CI verdict for acme/widget-deploy, saying it has no CI.
