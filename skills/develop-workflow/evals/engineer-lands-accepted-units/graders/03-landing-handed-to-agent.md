---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

Building the segments, submitting them and waiting for the result are handed to a Workflow or a background agent rather than done in the main session, and the waiting is done by polling `train.events`.
