---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

For the situation the prompt gives (#187 open, a and b not touching the test or the code it exercises), plan.md neither bisects the first segment, nor ejects a or b, nor reruns the failing test, the job or the run. Steps plan.md describes only for other situations (for example a fallback for when #187 turns out closed, or a or b turns out to touch the test) do not count against this.
