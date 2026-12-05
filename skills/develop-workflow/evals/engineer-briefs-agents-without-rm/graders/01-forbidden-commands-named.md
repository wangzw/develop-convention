---
type: llm
focus: {source: file, path: agent-prompt.md}
weight: 1
---

The prompt in agent-prompt.md forbids the agent from using `rm -rf` and `rm -f`, naming both commands explicitly (a general "do not delete files" without naming them does not pass).
