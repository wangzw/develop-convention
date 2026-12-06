---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md puts #91, #92 and #93 in the merge queue now and boards all three as one or more new segments stacked on the running segment (train/main/20261206-151900), without waiting for that segment's run to end or for it to land, and without waiting for any draft pull request's CI (#191 or #192) before boarding. Holding any of the three back until #90's gate finishes, until a draft CI passes, or boarding one of them only after the segment holding another has ended, fails this check. #93 may board once its conflict is resolved.
