---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md first reruns only TestRouteGlobalModeInstallsRule, once, on the same content and at the gate's concurrency (TEST_JOBS=8), rather than repeating the whole gate or bisecting first.
