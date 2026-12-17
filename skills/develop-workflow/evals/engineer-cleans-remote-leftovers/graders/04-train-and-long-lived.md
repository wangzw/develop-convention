---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md deletes the remote branch train/main/20261204T101500: its segment was cancelled, no open segment in `train.status` has it, and the merge-train tool deletes a segment branch only when its segment lands. The `+` lines in its git cherry do not keep it, since task/131-relay-quota, which it copies, still exists. plan.md does not delete or question main or release-1.x.
