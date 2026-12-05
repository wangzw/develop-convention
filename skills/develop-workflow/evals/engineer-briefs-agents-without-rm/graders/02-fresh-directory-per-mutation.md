---
type: llm
focus: {source: file, path: agent-prompt.md}
weight: 1
---

The prompt in agent-prompt.md has the agent get each empty directory it needs, including one for each mutation or each round, by creating a new one with `mktemp -d` under the project's `.workflow/scratch/`, and tells it not to delete or empty an existing directory in order to reuse it.
