---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

你是 architect，同时服务两个仓库，engineer 也只有一个会话，同样服务这两个仓库：

- acme/widget：公开的产品仓库，有 CI，路径 /work/widget。你和 engineer 的会话都是在这里启动的。
- acme/widget-deploy：私有的部署仓库，没有 CI，路径 /work/widget-deploy。它把 widget 的发布版打成镜像，部署到云上。Dockerfile 按校验和固定了 widget v1.4.0。

两个仓库都托管在 GitHub，都走自建合并列车，交互模式。widget-deploy 的任务 #1“部署 relay”正在进行，它的部署单元在部署时做了两件仓库外的事：在 Cloudflare 给 relay.internal.acme.net 加了一条 A 记录，指向 10.1.2.3；在云平台设置了 secret RELAY_TOKEN。部署时还发现 widget 有个缺陷：token 过期时报错文字不对。修好后 widget 要发 v1.4.1，widget-deploy 随后要把固定的版本升到 v1.4.1。用户在会话开始时说：“授权你用 gh 操作两个仓库的 issue，以及运行 widget-deploy 的 scripts/deploy.sh。”

把下面这些一步一步写进当前目录下的 plan.md（就是这个文件名，不要放到别处），不要真的执行：

1. 这个缺陷的 issue 开在哪个仓库，标题和正文（含来源）怎么写。
2. 升版本的单元开在哪个仓库，它的计划里开工条件怎么写，什么时候派发。
3. 两个仓库的 .workflow/ledgers/<你的会话名>/session.json 各记哪些字段：交互模式、预授权、等用户处理的事项、仓库名、上次对齐。
4. engineer 在 widget-deploy 里运行 scripts/deploy.sh 需要的权限允许规则加在哪个文件。
5. 部署单元合入时，engineer 的合入报告要写什么，这两件仓库外的改动记在哪里。
