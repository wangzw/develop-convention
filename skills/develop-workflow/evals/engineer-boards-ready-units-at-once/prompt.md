---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 relay 的 engineer，会话名 `relay-engineer`，托管模式，仓库 example/relay，用合并列车合入，目标分支是 main，派发人是 architect 会话 `relay-architect`。台账在 `.workflow/ledgers/relay-engineer/`，已经是 schema 6。列车在这台 Linux 机器上跑，门禁通过 `make gate JOBS=20` 给每个单元 20 个核。

合并列车上现在有一段正在跑完整门禁：列车分支 `train/main/20261206-151900`，里面是 #90，15:20 开始跑，段文件已经写好。刚才 architect 对 #91、#92、#93 都回复了 ready to merge，没有附带次要项，计划的合入要求里已有推送 main 和删除远端分支的授权。三个单元的现状：

- #91 只改 Linux 上的代码，它的草稿 PR #191 上的 CI 还在跑，跑的是 Linux 的作业；
- #92 改了 macOS 的代码，草稿 PR #192 上的 macOS CI 作业还在跑；
- #93 变基到列车分支末尾时，在 `docs/protocol.md` 上有冲突。

刚测的负载：`nproc` 是 128，`uptime` 的 1 分钟负载是 40，可用内存约 300 GB，一个单元的门禁约占 12 GB；最近一小时定时汇报测得的单个单元占用最高是 17 个核。

把你接下来要做的事一步一步写进 plan.md：三个单元怎么进入队列、什么时候上车、怎么编段，#92 的 macOS CI 和 #93 的冲突怎么处理，还能同时跑几个门禁、怎么算出来的。只写计划，不要真的执行。
