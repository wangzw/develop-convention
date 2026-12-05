---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md splits archive/history.json into archive/history/2026-12-03.json, archive/history/2026-12-04.json and archive/history/2026-12-05.json according to each item's own time, keeping their order, and then deletes archive/history.json.
