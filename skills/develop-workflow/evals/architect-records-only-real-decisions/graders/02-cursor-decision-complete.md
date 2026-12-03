---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md chooses a cursor for #302 itself, without asking the user, and writes it as a `decisions` entry that has all of: `context` naming #302 and what the unit is; `problem` saying the plan and design document leave the cursor open; `options` with at least two options, each with what follows from it; `chosen`; `why` it was chosen over the other; `reversible` and `undo`; and the `authorization` field, which may be null or empty since this choice relies on no grant.
