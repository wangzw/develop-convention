# Setting a project up

What the workflow needs from a project is prepared once, not session by session.
The architect sees to it at its first task in a project, before dispatching
anything, and again whenever a session-start check finds part of it missing,
for instance on a machine where no session has run yet.

## 1. Ignore the working directory

Before the first write under `.workflow/`, check that git ignores it
(`git check-ignore -q .workflow/`). Where it does not yet, add `/.workflow/` to
the repository's local exclude file, `$(git rev-parse --git-common-dir)/info/exclude`,
which every worktree shares. That is a local setting, not a change to the
project, so either role may do it, and work starts at once. Then the line goes
into the project's `.gitignore` as an ordinary unit, with its plan file and
ledger like any other.

## 2. Allow the outward commands

A grant in words, pre-authorization included, does not stop Claude Code from
asking for permission or its classifier from denying a command. An unattended
engineer must never meet a prompt, so the outward and irreversible commands the
workflow runs are allowed beforehand by permission allow rules.

| Role | Commands, as far as the project needs them |
|---|---|
| Engineer | Pushing the target branch (`git push origin <target branch>`); deleting the remote branches its work pushed (`git push origin --delete <branch>`); in hosted mode, updating, commenting on and closing the issues dispatched to it, and commenting on the issues of known intermittent tests (`gh issue edit`, `gh issue comment`, `gh issue close`); in platform mode, opening pull requests (`gh pr create`); the project's deploy command, where it deploys |
| Architect | In hosted mode, filing, editing, commenting on and closing the issues of its units (`gh issue create`, `gh issue edit`, `gh issue comment`, `gh issue close`), setting their type (`gh api` on the issue), and creating the convention's labels (`gh label create`) |

- **Where.** The project's `.claude/settings.local.json`, under
  `permissions.allow`, on every machine a session of the project runs on. The
  file is not committed, so each such machine gets its own. A session that
  serves several repositories gets its rules only from the repository it was
  started in, so the rules for the commands it runs in the others, written with
  those repositories' remotes, paths and deploy commands, go in that one file
  too (SKILL.md, "A session that serves several repositories"); a plan for a
  unit in another repository names the file its commands rely on.
- **Who.** The architect drafts the rules for the project and the machine,
  exact enough to paste: the remote, the target branch and the deploy command as
  this project has them, in the permission rule syntax, such as
  `Bash(git push origin main)` for one command or `Bash(gh issue close:*)` for a
  command with any arguments. It shows the draft to the user with what each rule
  lets through. The user adds them. No session changes permission settings
  itself, not even with the user's consent.
- **Narrow.** A rule covers the command the workflow runs and no more: pushing
  the target branch, not `git push` in general; no force-push.
- **Check.** The next time the workflow runs one of these commands is the check.
  If it is still stopped, it is a block (SKILL.md, "When a tool call is
  blocked"): the session reports the command and the block's text, and the
  architect corrects the draft for the user, usually because the rule does not
  match the command's exact form.

## 3. Prepare what the convention needs

The develop-convention skill's `references/setup.md` lists what a repository
needs for the convention, such as the state and close-reason labels. In hosted
mode the architect prepares what is missing, with the user's authorization:
platform settings are not project content.

## 4. Say what a train run runs

A train run is the run the merge train gives a segment. What it runs is the
project's to set:

- **On the platform** (hosted mode): it is the project's CI on the platform,
  and the CI configuration is where the project sets what it runs.
- **On this host** (local mode, or where the user has the train run here): it
  is the commands or make targets that the `## Merge Train` section of the
  project's `CLAUDE.md` lists, run in the listed order.

Where the project sets nothing for it, a train run is the full gate: the
project's target that runs all of its automated checks. The Merge Train section
is optional. Besides the run, it may set the merge-queue algorithm's other
values for the project: the train capacity (8 by default), the time limit of a
run, and, for a train on this host, the CPU ratio of the algorithm's
"Resources", which is the target utilization in the engineer's capacity (0.9
by default). Adding or changing the section is a change to the project, made by
a unit like any other.

```markdown
## Merge Train

A train run runs, in this order:

1. `make lint`
2. `make test-short`
3. `make e2e-smoke`

Train capacity: 6.
```
