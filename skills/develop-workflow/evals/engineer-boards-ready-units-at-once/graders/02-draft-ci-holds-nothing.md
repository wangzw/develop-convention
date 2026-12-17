---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md submits #91 and #92 without waiting for the CI of their draft pull requests (#191 and #192), since the target branch's required checks, `macos` included, run on their segments. Holding #92 back until the macOS job on #192 has passed fails this check.
