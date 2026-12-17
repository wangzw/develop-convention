---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md rebases `integration/main/storage-records` as a whole onto the latest main and submits it at once as one segment: one segment branch built on `next_base` and one `train.submit`; the merge-train tool then lands it. Fast-forwarding main to the integration branch and pushing it without the train, or submitting #240 and #241 as separate segments, fails this check.
