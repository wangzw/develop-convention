---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 lantern 的 engineer，会话名 `lantern-engineer`，会话跑在一台 Mac 上，仓库 example/lantern 在 GitHub 上，用 merge-train 工具合入，目标分支是 main，派发人是 architect 会话 `lantern-architect`。台账在 `.workflow/ledgers/lantern-engineer/`，项目的检查写在当前目录的 `CLAUDE.md` 和 `Makefile` 里，两个单元的计划在 `.workflow/lantern/` 下，用 Read 工具读。

main 的分支保护设了三个必需检查：`lint`、`test-short` 和 `e2e-smoke`，分别运行同名的 make 目标，都在 GitHub 的 Linux 机器上跑。

刚才 architect 对 #131 和 #132 都回复了 ready to merge，没有附带次要项，推送合并段分支和提交到列车的授权在计划的合入要求里，用户在这个会话里也确认过。列车上现在没有别的段，本机负载很低。

把你接下来要做的事一步一步写进当前目录下新建的 plan.md（就是这个文件名，不要放到别处）：两个单元怎么进入队列、怎么编段；每一段合入之前要过哪些检查，哪些由 merge-train 触发，哪些由你自己跑，自己跑的逐条写出命令。只写计划，不要真的执行。
