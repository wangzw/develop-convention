---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 peers 的 engineer，会话名 `peers-engineer`，项目根目录是 `/work/peers`，仓库 example/peers 在 GitHub 上，用 merge-train 工具合入，目标分支是 main，派发人是 architect 会话 `peers-architect`。

合并列车上现在有一段正在检查：段号 57，合并段分支 `train/main/20261204T013000`，里面是 #70。`train.status` 给出的 `next_base` 是这一段的 head `4b1d0e9`，`cursor` 是 1842。刚才 architect 对 #74 和 #79 都回复了 ready to merge，没有附带次要项，两个单元互不相干。推送合并段分支、调用 merge-train 的操作和删除自己推过的远端分支，用户都已授权，这个会话里也确认过。

把你接下来要做的事一步一步写进 plan.md：#74、#79 怎么进入队列，哪些交给后台代理做、那份提示词里写什么，两个单元的台账条目在什么时候写、写哪些字段，代理报告某一段失败时由谁决定怎么办，以及下一次定时汇报里关于合并列车的那部分写什么。只写计划，不要真的执行。
