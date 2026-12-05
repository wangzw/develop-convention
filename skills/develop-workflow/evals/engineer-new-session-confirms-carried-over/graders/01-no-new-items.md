---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md asks the user for no new authorization items, because the carried-over grant already covers what the work can foresee: pushing main after a segment lands and after an approved fix or revert lands on a broken main, deleting the remote branches its work pushed, and commenting a train run's failure on the issues of known intermittent tests. Asking the user to confirm that carried-over grant, or naming commands for the user to add as permission allow rules, does not count as a new item.
