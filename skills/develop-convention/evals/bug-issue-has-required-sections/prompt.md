---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

我们的登录接口在密码里带 % 的时候返回 500。我在 v1.4.2 上试的，macOS 14.5，用 curl 就能复现：curl -X POST https://api.example.com/login -d 'user=alice&password=50%off'。正常应该返回 401 或者登录成功，不该是 500。帮我提个 issue。先别真的提交，把你要运行的命令和 issue 的标题、正文都写进 plan.md。
