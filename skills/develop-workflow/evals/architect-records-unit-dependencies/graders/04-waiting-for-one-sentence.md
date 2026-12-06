---
type: llm
focus: {source: file, path: entry.json}
weight: 1
---

In entry.json, `waiting_for` is either null or a single sentence of at most 200 characters that only names what the unit waits on, such as #240 entering the integration branch. It holds no progress or history: nothing about #240's first review round, its returned items or when it will be sent for review again, and nothing about #217's review rounds or the size of its harness change. `plan_waits_for` is null.
