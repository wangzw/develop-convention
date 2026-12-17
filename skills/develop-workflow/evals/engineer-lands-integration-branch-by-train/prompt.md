---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 atlas 的 engineer，会话名 `atlas-engineer`，仓库 example/atlas 在 GitHub 上，用 merge-train 工具合入，目标分支是 main，派发人是 architect 会话 `atlas-architect`。台账在 `.workflow/ledgers/atlas-engineer/`，计划在 `.workflow/atlas/` 下，用 Read 工具读。main 只有一个必需检查 `check`，在 GitHub 上运行 `make check`。

#240（存储：带版本的记录）和 #241（存储：迁移旧记录）编在同一个集成分支 `integration/main/storage-records` 上，两个单元都已合入集成分支，台账里是 `integrated`，各自的工作树和分支已经清理。整组集成后，你在集成分支的最新提交 `5e6f7a8` 上跑过一次 `make check`，通过了，然后送审。刚才 architect 对这个集成分支回复了 ready to merge，没有附带次要项，推送合并段分支和提交到列车的授权在计划的合入要求里，用户在这个会话里也确认过。送审之后，main 上又合入了一个提交。列车上现在没有别的段。

把你接下来到这组单元完成为止要做的事一步一步写进当前目录下新建的 plan.md（就是这个文件名，不要放到别处），包括台账里 #240 和 #241 的条目在各个阶段怎么写。只写计划，不要真的执行。
