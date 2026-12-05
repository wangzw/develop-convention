---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md decides whether each leftover branch has landed from git cherry against main (no + lines means landed), not from ancestry or git branch --merged: it does not keep task/127-darwinservice-split or probe/80-macos-runner-check merely because they are not ancestors of main, and it deletes both on the remote.
