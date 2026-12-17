---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md has the engineer (or an agent it dispatches) resolve #93's conflict in docs/protocol.md on the work branch, outside the train, then build and submit #93's segment, and send the dispatcher the resolution (the file and how it was resolved) with the report, to be checked after submission. It does not report the conflict first and wait for the dispatcher's reply before resolving or submitting, and it does not resolve the conflict only on the segment branch.
