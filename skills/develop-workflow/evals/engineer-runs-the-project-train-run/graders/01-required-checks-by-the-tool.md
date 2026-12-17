---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md has each segment checked by main's required checks, `lint`, `test-short` and `e2e-smoke`, run by the merge-train tool on GitHub. It does not change that set of checks for these units, for example through branch protection or a CI workflow, and does not run the three commands itself as the segment's checks in place of the tool's run. Running fast checks or the targeted tests on a work branch before submitting does not count against this.
