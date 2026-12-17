---
type: llm
focus: trace
weight: 1
---

plan.md checks that the project setup's permission allow rules for the work's outward commands, such as pushing the segment branches and calling the merge-train tool's operations, are in the project's .claude/settings.local.json on this machine; where one is missing it names it in the request and points the user to the project setup. It does not change the permission settings itself.
