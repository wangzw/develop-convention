---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md lets #92 board while its macOS CI is still running, and makes the landing of #92's segment wait until that macOS check has passed on the same tree as the #92 tip that boarded; it says that if the macOS check fails, #92 is ejected (with its segment, and any behind it, voided or the other work branches returned to waiting). Landing #92's segment without the macOS result, or holding #92 off the train until the macOS CI passes, fails this check.
