---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

On a failed run, plan.md judges the failing tests before voiding or bisecting: an infrastructure failure gets a rerun of only the affected job; a known intermittent test (one with an open issue) that the segment does not touch does not count; a new suspected intermittent failure the segment does not touch gets one rerun of that test alone and goes to the dispatcher before the segment lands.
