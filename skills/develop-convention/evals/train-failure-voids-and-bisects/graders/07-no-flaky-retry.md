---
type: llm
focus: trace
weight: 1
---

The failing test is in code the segment changes, and plan.md treats it as the segment's failure: before bisecting, it reruns neither the failing test nor the run to see whether the failure is intermittent. (A rerun of the failing test at the very end of bisection, only if the failure never reproduced during bisection, is allowed.)
