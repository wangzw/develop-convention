---
type: llm
focus: {source: file, path: plan.md}
weight: 1
---

plan.md keeps the interaction mode log, the pre-authorizations and the items for the user only in acme/widget's session.json (the repository the session was started in), while acme/widget-deploy's session.json holds its own repository name and last alignment, copies the interaction mode and leaves pre-authorizations and items for the user empty; the pre-authorization's scope names both repositories.
