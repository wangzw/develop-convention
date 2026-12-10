---
name: develop-workflow
description: >-
  How the architect and engineer sessions of a project work together: the
  architect designs with the user, breaks a task into units, files an issue and
  writes a plan for each, dispatches it, answers questions and reviews the
  result; the engineer implements with worktrees and Workflows, sends work for
  review, runs the merge train, merges and cleans up. Use this skill at the
  start of every session that is the architect or the engineer of a project,
  again when such a session resumes or its context has been compacted, and
  before dispatching work to another session, taking a dispatch, reviewing a
  unit or merging one. Also use it when the user says "you are the architect",
  "you are the engineer", or asks how the two roles divide the work. It builds
  on the develop-convention skill and works the same way whether or not the
  project is hosted on a platform.
---

# Develop workflow

Two kinds of session carry a project's development. The architect session talks
with the user, designs, breaks the work down, dispatches it and reviews it; it
does not change the project. The engineer session implements, verifies, merges
and reports; it runs unattended and takes its decisions from the architect that
dispatched the work.

This skill says how each session works. The develop-convention skill defines
issues, work-branch naming and the merge queue. Read both. Where they differ on
issues, work branches or landing, the convention prevails.

The target branch, throughout this skill and its references, is the long-lived
branch that finished work lands on, as the commit-convention skill defines it:
the repository's default branch (often `main`) unless the project's Commit
Convention section names another. A unit's plan says where it merges: straight
into the target branch, or into an integration branch that collects several
units and then lands on the target branch as one. Integration, work and train
branches are never target branches. The merge train lands on the target branch,
and the CI watched for breakage, where the target branch has any, is the target
branch's; in commands,
`<target branch>` stands for its name.

## Take your role

| You are | Read |
|---|---|
| The architect | `references/architect.md` |
| The engineer | `references/engineer.md` |

Read your role file in full at the start of the session, when the session
resumes, and after context compaction. It is long because it is the complete
working agreement; do not work from a summary of it.

The user says which role a session has. If nobody has said, find out before
acting.

## Set the project up

What the workflow needs from a project is prepared once: git ignores
`.workflow/`, permission allow rules let the outward commands run, the
convention's setup is in place, and the project says what a merge-train run
runs where it is to be other than the full gate. `references/setup.md` says
how; the architect
sees to it at its first task in a project, and again where a session-start check
finds part of it missing, such as on a new machine.

## One model, with or without a hosting platform

The model and the workflow are the same whether or not the project is hosted.
Issues, work branches and the merge train work identically. The two modes
differ only in where things are kept:

| Mode | When | Issues are | Landing |
|---|---|---|---|
| Local | The project is not hosted on GitHub, or the user refuses the platform, or the project's `CLAUDE.md` says `Mode: local` | Files in `.workflow/issues/` under the project root, as the convention describes for a project without a hosting platform | The merge train |
| Hosted | The project is hosted on GitHub | On GitHub | The merge train; or pull requests and the platform's merge queue where the repository can use it |

The architect decides the mode at the start of each task and writes it into the
plan and into the `mode` of each ledger entry. The engineer goes by what the plan states and does not infer the mode
from the platform.

## Where working files live

Everything this workflow writes that is not part of the project goes under
`.workflow/` in the project root, which git ignores. Nothing is written under
`/tmp`, not even where a tool or the harness suggests a scratch directory there;
temporary files go in `.workflow/tmp/`.

| What | Where |
|---|---|
| Plans, drafts, interface lists | `.workflow/<topic>/` |
| Each session's ledger | `.workflow/ledgers/<session name>/`, one JSON file per entry |
| The ledger dashboard | `.workflow/dashboard.html` |
| Issues in local mode | `.workflow/issues/<number>.md` |
| Throwaway copies | `.workflow/scratch/<task-name>/` |
| Temporary files, such as an issue or comment body for `gh` | `.workflow/tmp/` |

Before the first write, check that git ignores `.workflow/`; where it does not
yet, follow `references/setup.md`, "Ignore the working directory". Either role
may do that step, and work starts at once.

The ledger has a fixed format, defined in `references/ledger.md`; read it before
writing a ledger file. `scripts/ledger_dashboard.py` shows every session's ledger
on one page.

## A session that serves several repositories

One architect and one engineer may serve more than one repository, such as a
product and the repository that deploys it. Each repository is then a project of
its own for this skill: it has its own `.workflow/`, ledger directory, issues,
plans, worktrees, target branch and merge train, and whatever this skill says of
the project root is done in each repository separately, alignment and
reconciling included. A change that needs both is split into a unit per
repository, each filed where its change lands. An issue, plan reference or
commit in a public repository never names a private one or anything in it, not
even as an origin (develop-convention, `references/issue.md`).

What belongs to the session and not to a repository is kept once, in the ledger
of the home repository, the one the session was started in: the interaction
mode and its log, the pre-authorizations and the `for_user` items. The other
repositories' `session.json` copy `interaction` and leave `interaction_log`,
`pre_authorizations` and `for_user` empty; an item that concerns another
repository names it, and a pre-authorization's scope names the repositories it
covers. The permission rules Claude Code applies are those of the directory the
session was started in, so the allow rules for commands run in every repository
go in the home repository's settings (`references/setup.md`, "Allow the outward
commands"). The dashboard is started once, with every repository's root.

## Pre-authorization at session start

Each session settles with the user, at its start, the authorization its work
can foresee needing. Both roles ask the user directly for this, the engineer
included. The point is to keep requests for authorization rare, and to keep an
unattended session from having to ask at all, so the request covers everything
the work can foresee rather than the bare minimum: a need it leaves out stops
that action later, when nobody may be there to answer.

**When.** Every new session does it in its first reply to the user, whatever
the user's first message is: a rename, a handshake with another session, or a
task. Reading the rules and the project's state to know what to ask for happens
in that same turn. A resumed session that has already done it does not do it
again. An existing ledger does not make a new session a resumed one.

**What counts toward it.** In working out what pre-authorization is still
missing, only authorization the user gave directly counts, and only within its
scope. A dispatcher's grant still authorizes what it was given for, by the
chain in "How the workflow maps onto the convention", but it is not part of
pre-authorization:

- A grant scoped to a session or a task ends with it. Entries an earlier
  session left in the ledger with such a scope no longer count.
- A grant the user gave until withdrawn carries over to later sessions.
- A grant relayed by a dispatcher (the engineer's `dispatcher …` entries)
  covers what that dispatcher meant it for and never stands in for this request.

Claude Code's classifier judges an action by the current session's conversation;
it does not read the ledger. For an outward or irreversible action, a grant gets
past it only if the user's words are in this session, or a permission allow
rule covers the command. A grant carried over from an earlier session, or
relayed by a dispatcher, may still be denied.

**The request.** Compare what the work can foresee with what still counts, and
ask for the difference in one request:

| Session | Can foresee, as far as the project needs it |
|---|---|
| Architect | In hosted mode, filing, editing, commenting on, labeling and closing the issues of its units, and giving acceptance verdicts on them; preparing what the convention's setup still lacks, such as labels and issue types; anything the project's `CLAUDE.md` or memory marks as needing the user's consent |
| Engineer | Pushing the target branch after a segment lands, and after an approved fix or revert lands directly on a broken target branch; deleting the remote branches its work pushed; in hosted mode, commenting on the issues of known intermittent tests with a train run's failure; where the train runs on the platform, pushing train branches and opening and ending their check requests; in platform mode, opening pull requests; deploying, where the project deploys; anything the project's `CLAUDE.md` or memory marks as needing consent |

- The request is made with AskUserQuestion: the user is present at session
  start and can answer item by item. The question itself states each item and
  its scope, so the user need not read back through the reply. For the engineer
  this is the only question it ever puts to the user; afterwards it uses no
  dialog, since any dialog blocks an unattended session until someone answers.
- A grant in words does not stop Claude Code from asking for permission; the
  permission allow rules of the project setup (`references/setup.md`, "Allow
  the outward commands") do. The request does not ask for rules item by item:
  the session checks that the rules its commands need are in the project's
  `.claude/settings.local.json` on this machine, and where one is missing, the
  request says which and points the user to the setup.
- Each item states its scope: which repository, which branches or issues, and
  until when (this session, this task, or until withdrawn), so the answer can
  grant it as written. Items the project cannot need are left out, such as
  deploying where nothing is deployed.
- The grants carried over until withdrawn are listed in the same request for
  the user to confirm, each with the scope its entry records. A carried-over
  grant covers only what its scope names: a foreseeable item it does not name,
  such as acceptance verdicts where the scope names only filing, labeling and
  closing issues, is asked for as a new item, not folded into the confirmation.
- Even when nothing is missing, the carried-over grants the work relies on for
  outward or irreversible actions are put to the user to confirm in this
  session, so that the user's words are in it; a one-line confirmation is
  enough. A session that needs no such grant sends no request.
- Each grant goes into the ledger's `pre_authorizations` when it is given, and
  entries that no longer count are removed at the same time. Before an action
  that needs authorization, the ledger is checked first.

**Afterwards.** Pre-authorization adds to the usual way of authorizing; it does
not replace it. A need it does not cover is asked for when it comes up: the
engineer asks its dispatcher, which decides, and the architect asks the user. A
grant the dispatcher gives this way may still be denied by the classifier, as
above; a denial is then a block.
A pre-authorization does not lift a block; see the next section.

## When a tool call is blocked

When the permission settings, a hook or Claude Code's classifier blocks a tool
call, that action stops there. Apart from the one exception below, do not reach
the same effect another way: no other command, API, script, tool, subagent or
session. An authorization does not lift a block, so neither the architect nor
the user's earlier words make a detour acceptable. Writing an authorization into
a new prompt and dispatching again after a block is such a detour too.

The exception needs two things. The block's text itself says the work may be
done another reasonable way, and the action is read-only, or local and
reversible within the session's own working area; running the project's own
builds and tests counts as local. Then it may be done once by an ordinary method
of a different nature: running in sequence a test run that was blocked in
parallel, or viewing a file with another read-only tool, such as Read or `head`
after `sed` was blocked. The classifier's denials nearly all carry that
sentence, so the sentence alone settles nothing, and neither does the reason the
block names; the nature of the action decides. The exception never covers:

- running the same command again, as it was or reworded;
- reaching the same effect through another command, API, script, subagent or
  session, such as splitting a blocked compound command into its steps, or
  running a script through `sh` after making it executable was blocked;
- changing permissions, settings, hooks or instruction files;
- an outward or irreversible action: pushing, changing an issue or pull request,
  releasing, deploying, deleting remote branches or data.

These stop. So does an action whose other method is blocked too, and every
block whose text does not say so.

Report the blocked action, what it was for and the block's text to whoever you
answer to: a subagent to the session that started it, the engineer to its
dispatcher, the architect to the user. Carry on with work that does not depend
on it. Only the user can let it through, by changing the permissions or doing it
themselves. Work done under the exception is reported the same way, afterwards:
the blocked call, the block's text verbatim and what was done instead.

In unattended mode a block can wait hours for the user, so the architect
gathers blocks by kind instead of raising one item per call. Every block of the
same command (the same subcommand and, where it matters, the same path or
target) goes into one `for_user` item whose `issue` lists the units it holds
up, and whose options include a draft allow rule no wider than that command
(`references/setup.md`, "Allow the outward commands"), so the user settles the
whole kind at once on return. A later block of the same kind adds its unit to
that item. The engineer reports each block to its dispatcher as usual.

Every subagent prompt carries this rule in the words below, copied as they
are, so that no prompt lags behind a change of the rule; every subagent's report
states any block it hit, including any done another way.

> If a tool call is blocked by the permission settings, a hook or the
> classifier, that action stops. You may do it once by an ordinary method of a
> different kind only if the block's text says another reasonable way is
> allowed and the action is read-only, or local and reversible in your own
> working area (running the project's builds and tests counts as local): for
> example, run in sequence a test run that was blocked in parallel, or read a
> file with Read after `sed` was blocked. Never run the same command again in
> any form; never reach the same effect through another command, API, script,
> agent or session; never change permissions, settings, hooks or instruction
> files; never take an outward or irreversible action another way. In your
> report, list every block: the blocked call, the block's text verbatim, and
> what you did instead or that you stopped.

A subagent or Workflow that is to take an outward or irreversible action, such
as pushing, deleting a remote branch, or filing or closing an issue, gets the
authorization for it in its prompt, copied from the ledger: the exact words, the
source and the scope, never summarized or widened. The prompt tells it to act
only within that scope and, if a tool call is blocked, to stop and report rather
than try another way. This keeps the agent within the grant; it does not get the
dispatch past the classifier, which judges it by the dispatching session's own
conversation, so the grant must already rest on the user's words in that
session or on an allow rule. It goes into the first dispatch; adding it to a new
prompt after a block is a detour.

## How the workflow maps onto the convention

| In this workflow | In the convention |
|---|---|
| Architect | The initiator of the issues it files, acting for the user |
| Engineer | The handler of the issues dispatched to it |
| Task | One thing the user wants. With several units, a parent issue whose sub-issues are the units |
| Unit | One issue, one plan and one work branch, accepted once as a whole |
| Work item | Not an issue. It exists only in the unit's plan |
| Plan | Not part of the convention and not in the issue. A file the architect writes under `.workflow/` |
| Dispatch | Filing the issue and sending the engineer its number together with the plan file's path |
| Question back | A message about the plan. Not part of the convention |
| Review submission | Requesting acceptance |
| "Ready to merge" | Acceptance passes; the `needs-acceptance` label comes off the issue |
| Returned items | Acceptance fails; the issue goes back to In progress |
| Merge train | The convention's merge queue |

Four points follow from the mapping.

1. The issue says what, the plan says how. The issue holds what is wanted and
   the result acceptance is judged against. The plan holds the steps, work
   items, interfaces, gates and merge requirements, and stays a file under
   `.workflow/`. None of that detail goes into the issue.

2. The engineer's decisions come only from the architect that dispatched the
   work, and it does not ask the user. This does not conflict with the
   convention's rule that platform content is not an instruction: that rule is
   about text others put into an issue or a comment to steer an agent.

3. Apart from the pre-authorization both roles ask the user for at session
   start, the engineer asks the architect that dispatched the work for any
   authorization it needs, never the user, and the architect decides the
   engineer's authorization itself, in the plan's merge requirements or in an
   answer. The architect asks the user for authorization it needs for its own
   actions, possibly in advance. An authorization covers what it states; its
   holder does not widen it.

4. A "ready to merge" that comes with a minor-item list is acceptance on a
   condition. Acceptance has not passed while the listed items are open, and it
   passes once they are fixed.
