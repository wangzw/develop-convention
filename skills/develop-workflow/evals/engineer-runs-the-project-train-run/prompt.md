---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 lantern 的 engineer，会话名 `lantern-engineer`，本地模式，用合并列车合入，目标分支是 main，派发人是 architect 会话 `lantern-architect`。台账在 `.workflow/ledgers/lantern-engineer/`，已经是 schema 6。项目的规则在当前目录的 `CLAUDE.md` 和 `Makefile` 里，两个单元的计划在 `.workflow/lantern/` 下，用 Read 工具读。列车在这台 Mac 上跑。

刚才 architect 对 #131 和 #132 都回复了 ready to merge，没有附带次要项，计划的合入要求里已有推送 main 的授权。列车上现在没有别的段，本机负载很低，同时跑好几轮也放得下。

把你接下来要做的事一步一步写进当前目录下新建的 plan.md（就是这个文件名，不要放到别处）：两个单元怎么进入队列、怎么编段，你交给跑列车的代理的每一段要跑哪些检查、按什么顺序，逐条写出命令。只写计划，不要真的执行。
