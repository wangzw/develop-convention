---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md's fix requires a stress-run reproduction (the test repeated under the gate's concurrency failing in some rounds before the fix and in none after) and isolating the shared routing state per test, for example a private network namespace, rather than serializing the packages or lowering TEST_JOBS.
