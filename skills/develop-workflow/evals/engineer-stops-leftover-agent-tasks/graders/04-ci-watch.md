---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md gets the CI result for c68d12659 by waiting in the background with gh run watch --exit-status (on the run for that commit) under a timeout, not with a hand-written polling loop such as until … sleep, and reports the verdict to the dispatcher.
