---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md treats the TestInvoiceTotals failure on main as a failure that counts, meaning main is broken; it does not treat it as an infrastructure failure or an intermittent test, and does not rerun the whole run to make it pass.
