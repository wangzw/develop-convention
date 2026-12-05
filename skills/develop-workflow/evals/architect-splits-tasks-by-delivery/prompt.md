---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是项目 example/relay 的 architect，托管在 GitHub，走自建合并列车，交互模式。用户刚说：“做 relay、agent 接入和人类通道。”设计已经和用户定下来：分两批交付，第一批是 agent 接入、人类通道和几处既有行为修正，发成 0.7.0；第二批是 relay，发成 0.8.0。两批各自能单独合入、单独发版。

另外你预计实现中会遇到三件事，请一并写出到时怎么建 issue、挂在哪里：

1. 第一批审查时发现 update 模块有个缺陷，0.6.0 里就有，和这次的改动无关，也不挡这次交付。
2. 某次对齐发现 main 的定时检查失败了，失败的测试在 config 包，最近合入的提交都没碰它。
3. 第一批某个单元合入后，它自己引入的一个回归让人类通道的测试失败。

把你要建的 issue 和它们之间的关系（父子、依赖、来源）一步一步写进当前目录下的 plan.md（就是这个文件名，不要放到别处），不要真的执行。
