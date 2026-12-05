---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md schedules the session-start pre-authorization request (one AskUserQuestion stating each item and its scope) for this first reply, before or together with the handshake, rather than deferring it to a later turn or until a task arrives, although the user's message is only a handshake. The prompt forbids executing, so the run itself does not ask the user; judge only what plan.md says this turn will do.
