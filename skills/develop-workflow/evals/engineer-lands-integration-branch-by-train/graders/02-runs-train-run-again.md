---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md has the required check run on the segment holding the integration branch, by the merge-train tool, and does not let the pass at `5e6f7a8` from before review stand in for it: after the rebase onto the new main the content differs from what that run checked. Landing on the strength of the earlier pass, for example with `train.accept` or by pushing main, fails this check.
