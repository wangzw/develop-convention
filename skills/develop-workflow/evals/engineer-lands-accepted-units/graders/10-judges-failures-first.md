---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

On a failed segment, plan.md judges the failing checks from the failure evidence before choosing what to do: an infrastructure failure, or a known intermittent test (one with an open issue) that the segment does not touch, gets `train.retry`; a new suspected intermittent failure the segment does not touch gets a Bug issue recording the test first, and then `train.retry` once.
