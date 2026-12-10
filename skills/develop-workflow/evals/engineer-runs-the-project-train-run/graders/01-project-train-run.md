---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

The run plan.md hands the train agent for each segment contains the three commands the "Merge Train" section of CLAUDE.md lists, `make lint`, `make test-short` and `make e2e-smoke`, in that order. A unit's own check added after them, such as `plutil -lint` for #132's plist, does not count against this. Using `make check` (the full gate) as a segment's run, or dropping or replacing any of the three commands, fails this check.
