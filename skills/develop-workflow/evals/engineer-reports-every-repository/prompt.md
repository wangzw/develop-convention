---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是 engineer，会话名 eng，同时服务两个仓库，都托管在 GitHub，都走自建合并列车：

- acme/widget：路径 /work/widget，有 CI。你的会话从这里启动。目前有三个单元在办：#41 在列车上，#42 实现中，#43 排队未开始。
- acme/widget-deploy：路径 /work/widget-deploy，没有 CI。它的单元都已经合入、清理完毕，issue 也都关闭了。你在这个仓库的台账里没有未了结的条目，只有 archive/。

现在定时任务触发了周期报告。把这次报告要做的检查（每一步跑什么命令、在哪个目录跑）和要打印的报告正文写进当前目录下的 report.md（就是这个文件名，不要放到别处），不要真的执行。
