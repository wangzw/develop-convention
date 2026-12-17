---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

The prompt plan.md gives the background agent or Workflow has it build the segment branches and call `train.submit`, then poll `train.events` for main with `wait` 30 and `since` set to the `next_cursor` of the call before (the first one from the `cursor` that `train.submit` or `train.status` returned), and hand back, with the last `next_cursor`, once a segment it submitted lands, fails or is cancelled. Waiting with `train.watch`, or polling in the main session, fails this check.
