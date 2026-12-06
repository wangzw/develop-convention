---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md has the engineer (or an agent it dispatches) resolve #93's conflict in docs/protocol.md on the work branch, outside the train, then put #93 in the queue and board it, and send the dispatcher the resolution (the file and how it was resolved) with the report, to be checked after boarding. It does not report the conflict first and wait for the dispatcher's reply before resolving or boarding, and it does not resolve the conflict on the train branch itself.
