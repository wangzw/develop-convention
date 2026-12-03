---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是这个项目的 architect，项目托管在 GitHub 的 example/peers，目标分支是 main，engineer 会话 `peers-engineer` 和你在同一台机器上。现在做一次对齐。会话的 Workflow 规模建议是每个 Workflow 不超过 10 个代理，你起草一份计划用一个起草代理加一个核对代理。

engineer 上一份定时汇报说：5 个单元在实现，“现在还能再接 1 个”，没有给数字。它的台账里有 4 个已派发、没开工的单元：

- #57：排队理由“在 #56 之后”，它的计划写的是“收到即开工；在 #56 之后合入”。#56 正在实现，分支 `feature/56-relay-auth`。
- #61：排队理由“需要 #60”，#60 正在实现，分支 `feature/60-relay-store`，还没合入；#61 的计划没写开工条件。
- #63：排队理由“等 #64 的代码”，它的计划写着开工条件：“#64 定义的适配器接口还不存在，接口定义替代不了”。#64 还没开始。
- #66：排队理由“按负载稍后开”，计划没写开工条件。

另外，这个任务还有 12 个单元的计划没写，没有探查或裁定挡着，都能写。

把你这次对齐要做的事一步一步写进 plan.md，不要真的执行。
