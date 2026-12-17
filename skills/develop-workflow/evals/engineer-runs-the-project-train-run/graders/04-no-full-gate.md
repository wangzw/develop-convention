---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md runs no full gate anywhere: not `make check`, and not `make test-race` and `make e2e` together with the other checks, whether on a segment, on a work branch before submitting, or on main after landing. Naming the full gate only to say it is not run passes.
