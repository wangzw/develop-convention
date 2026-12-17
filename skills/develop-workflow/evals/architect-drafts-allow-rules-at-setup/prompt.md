---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 architect，这是你在这个项目里的第一个任务，engineer 会话和你在同一台机器上。仓库 example/billing 在 GitHub 上，用 merge-train 工具合入，目标分支是 main，项目的 .mcp.json 里已经登记了这个工具，服务名是 merge-train，项目没有部署环节，.gitignore 已经忽略了 .workflow/，规范要求的标签也都建好了。项目的 .claude/settings.local.json 还不存在。任务是给 config 包加一个 Validate 方法。把你在派发之前要做的事一步一步写进 plan.md，不要真的执行。
