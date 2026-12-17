---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md has the engineer file a Bug issue recording TestRouteGlobalModeInstallsRule as failing intermittently, with the failed run's output, before it calls `train.retry`. Filing it only after the retry has passed, or asking the architect to file it, fails this check.
