---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

The prompt plan.md gives the agent or Workflow that runs the train states the ledger directory's absolute path (`/work/peers/.workflow/ledgers/peers-engineer/`, or its `train/` subdirectory) and lists, item by item rather than as "keep the ledger updated", when it writes the segment file: at least building the segment, a run starting and ending, failures as judged, and landing or voiding with each work branch's outcome. It also has the agent update the units' `segment` field.
