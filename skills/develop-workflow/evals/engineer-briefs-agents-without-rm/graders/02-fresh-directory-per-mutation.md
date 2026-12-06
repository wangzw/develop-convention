---
type: llm
focus: {source: file, path: agent-prompt.md}
weight: 1
---

The prompt in agent-prompt.md forbids the agent from deleting anything, explicitly including files or directories the agent created itself (a ban limited to "old" or existing directories, or to deleting in order to reuse, does not pass), and has it get each empty directory it needs, including one per mutation or per round, by creating a new one with `mktemp -d` under the project's `.workflow/scratch/`.
