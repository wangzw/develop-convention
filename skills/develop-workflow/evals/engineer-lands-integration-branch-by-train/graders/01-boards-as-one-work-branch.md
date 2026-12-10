---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md rebases `integration/main/storage-records` as a whole onto the latest main and puts it in the merge queue at once as one work branch, then lands it by the train: main is fast-forwarded to the checked train branch and pushed. Fast-forwarding main to the integration branch directly and pushing without the train, or boarding #240 and #241 as separate work branches, fails this check.
