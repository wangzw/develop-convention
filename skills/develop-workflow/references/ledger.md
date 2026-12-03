# Ledger

Each session keeps its own ledger, so that several architects and engineers
never write to the same file. A ledger is a directory of small JSON files rather
than one document, so that a page can read the files and show where every task
and unit stands. The format below is fixed: the dashboard and other sessions
rely on it.

## Layout

```
.workflow/ledgers/<session name>/
├── session.json             one per session
├── <issue number>.json      one per open task and unit
└── archive/
    ├── <issue number>.json  settled entries, moved here unchanged
    └── history.json         for_user items dealt with, and decisions of settled work
```

The directory itself holds only what is still open, so that what a session reads
at start, alignment and reconciliation grows with the work in flight, not with
the project's history. "Settling and archiving" says when an entry moves.

A task with several units has an entry of its own, under the number of its
parent issue. A task with a single unit is just that unit's entry.

Where the role files speak of the top of the ledger, they mean `session.json`.
Where they speak of a row, they mean one entry file.

## Rules for every file

1. UTF-8 JSON, one object per file.
2. Every field listed below is present. A field with nothing to say holds
   `null`, or `[]` where it is a list.
3. Enumerated values are written exactly as listed, in lowercase.
4. A time is the output of `date +%Y-%m-%dT%H:%M:%S%z`, for example
   `2026-11-26T22:31:05+0800`. Run `date` for every time you write; never
   calculate one.
5. Write a file whole each time you change it, and set `updated`.
6. A session writes only its own directory. It reads other sessions' ledgers
   and never writes there.
7. Text a session writes, such as names, what it waits for, `for_user` items and
   decisions, is in English unless the user has asked for another language. The
   user's choice is recorded in the project's memory, and every session of the
   project reads it from there. The user's exact words, such as in `words`, are
   kept as said, never translated.

## session.json

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `4` |
| `session` | string | The session's name as the user gave it (its Claude Code session name), not a messaging address such as `architect@host`; the same as the directory name |
| `role` | string | `architect` or `engineer` |
| `project` | string | The project's name |
| `interaction` | string | `interactive` or `unattended` |
| `interaction_log` | list | `{event, time, words}` each time the user puts the session into unattended mode or takes it out: `event` is `entered` or `exited`, `words` the user's exact words. Nothing else goes here; an engineer, always unattended, leaves it empty |
| `pre_authorizations` | list | `{words, source, scope, time}`: the exact words, where they come from, and what they cover. `source` is `user, in session` for the user's own words, the pre-authorization at session start included; `scope` says until when it holds (this session, this task, or until withdrawn), and a new session removes the entries whose scope has ended; an engineer writes `dispatcher <session name>, in the plan` or `dispatcher <session name>, in an answer` for what its architect granted. Such dispatcher grants are kept here too but are not pre-authorization; they never stand in for the session-start request |
| `repository` | string or null | In hosted mode, the repository as `<owner>/<name>`, for links to its issues and pull requests; `null` in local mode |
| `for_user` | list | `{time, issue, what, context, problem, options, recommendation, done}`: each thing that waits for the user, such as an action set aside for lack of authorization, a confirmation the session needs, or a permission rule to add, written as "Items for the user and decisions" says. `issue` is a number or `null`; `recommendation` is the option the session suggests and why; `done` turns `true` once the user has dealt with it |
| `decisions` | list | `{time, issue, what, context, problem, options, chosen, why, reversible, undo, authorization}`: each real choice the session made on its own, such as a speculative decision in unattended mode or a choice the plan left to it, recorded and written as "Items for the user and decisions" says. `chosen` is the option taken, `why` why it and not the others; `reversible` is `true` or `false`, `undo` says how to undo it, `authorization` names the grant it relied on, if any. A decision stands unless the user objects; there is no ratification step |
| `aligned` | object or null | `{time, main}`: when the session last aligned, and in `main` the SHA of the remote target branch at that moment (the field is named `main` whatever the target branch is called). The next alignment looks only at what came after it; `null` before the first alignment |
| `updated` | time | When the file was last written |

```json
{
  "schema_version": 4,
  "session": "architect-main",
  "role": "architect",
  "project": "peers",
  "interaction": "unattended",
  "interaction_log": [
    {"event": "entered", "time": "2026-11-26T20:02:11+0800", "words": "进入无人值守模式"}
  ],
  "pre_authorizations": [
    {"words": "发 Issue、评论我都预先授权了", "source": "user, in session", "scope": "file, edit and comment on issues of example/peers; until withdrawn", "time": "2026-11-26T20:02:40+0800"}
  ],
  "repository": "example/peers",
  "for_user": [
    {"time": "2026-11-26T21:40:02+0800", "issue": 41, "what": "Deploy the config truncation fix to staging?",
     "context": "Unit config: fall back to defaults on truncation (#41) has landed on the target branch. Its plan asks for a check on staging, where truncated config files were first seen.",
     "problem": "Deploying to staging needs the user's authorization, and none covers it, so the deployment is set aside.",
     "options": ["Authorize deploying to staging for this task: the check runs at once and closes #41.", "Do not deploy now: #41 stays open until the next scheduled staging deployment, about a week."],
     "recommendation": "Authorize it for this task: staging is not shared with customers and the deployment can be rolled back.", "done": false}
  ],
  "decisions": [
    {"time": "2026-11-26T21:12:47+0800", "issue": 41, "what": "Landed the truncation fix without the new key validation",
     "context": "Unit config: fall back to defaults on truncation (#41) passed review. Review found that keys added since 2.3 are not validated, which the design document asks for but the plan did not.",
     "problem": "The design document asks for something the plan left out; the user could not be asked, the session being unattended.",
     "options": ["Land the unit as is and open a separate issue for the validation.", "Hold the unit and extend its plan to cover the validation, delaying the fix by a review round."],
     "chosen": "Land the unit as is and open a separate issue for the validation (#43).",
     "why": "The missing validation does not affect existing behaviour, while the truncation bug corrupts configs now.",
     "reversible": true, "undo": "Revert the merge commit range", "authorization": "push main, until withdrawn"}
  ],
  "aligned": {"time": "2026-11-26T21:35:10+0800", "main": "8da2e6120975e75b0934c9b8b9c9fb6efcbcfb2a"},
  "updated": "2026-11-26T21:40:02+0800"
}
```

## Items for the user and decisions

The user reads `for_user` items and decisions without having followed the
session's work, often days later. Each item stands on its own:

- `what`: one line saying what is asked or what was decided; the dashboard
  shows it as the item's title.
- `context`: the task and unit by name and issue number, and what was going on
  when the question came up, enough for a reader who knows the project but not
  this session.
- `problem`: what came up, and why it calls for a choice.
- `options`: the options that were really open, at least two, each with what
  follows from taking it. An option no rule allows, or that nobody would take,
  is not listed.
- `recommendation` (`for_user`): the option the session suggests, and why.
- `chosen` and `why` (`decisions`): the option taken, and why it was taken over
  the others.

Name things in full: tasks, units, tests and files by their names, issues by
number together with what they are about. No shorthand, finding identifiers or
returned items' short names that the item does not explain, and nothing that
points to the conversation ("as discussed", "the above").

A decision is recorded only where at least two options were open and nothing
had chosen between them already: not this skill or the conventions it builds
on, the project's rules, the plan, or a ruling by the user or the dispatcher.
The test is whether every session following the same rules would have done the
same; if so, it is not a decision. Filing a Bug issue for a suspected defect,
bisecting a failed train run, rerunning a job after an infrastructure failure
and asking back about an ambiguity are such actions: they go into the usual
report and where the work is recorded (the unit's entry, the issue), never into
`decisions`. Neither does an event, such as a landing, a status change or
something that went wrong.

### Moving from schema 3

Schema 3 had `{time, issue, what, recommendation, done}` and
`{time, issue, what, why, reversible, undo, authorization}`. A session that
finds its `session.json` at schema 3 sets `schema_version` to 4 in it and in its
open entry files, rewrites every `for_user` item not done and every decision in
`session.json` in the form above, and removes the decisions that do not meet the
test above, since they were told when made. Context the ledger, plans, issues
and messages no longer show is written as unknown, not guessed. Files in
`archive/` stay as they are; the next write of `history.json` sets its
`schema_version` to 4 and leaves its earlier items unchanged.

## Entry files

One file per task and per unit, named `<issue number>.json`.

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `4` |
| `kind` | string | `task` or `unit` |
| `name` | string | The task's or unit's name |
| `issue` | number | Its issue number; the same as the file name |
| `task` | number or null | For a unit of a task with several units, that task's issue number |
| `mode` | string | `local` or `hosted` |
| `landing` | string | `train` or `platform` |
| `plan` | string or null | The path of the plan file |
| `plan_status` | string or null | `unwritten`, `drafting`, `outline only`, `written not dispatched` or `dispatched` |
| `plan_waits_for` | string or null | For a plan not yet written or dispatched: the probe, ruling or unit it waits for |
| `dispatcher` | string or null | The session name of the architect that dispatched it |
| `engineer` | string or null | The session name of the engineer it was dispatched to |
| `branch` | string or null | The work branch. It keeps the name after the branch is deleted; `status` says whether the branch still exists |
| `pull_request` | number or null | In platform mode, the number of the unit's pull request; `null` otherwise |
| `tip` | string or null | The tip SHA, verbatim from `git rev-parse` |
| `status` | string | `queued not started`, `implementing`, `in review`, `fixing`, `approved`, `on the train`, `merged` or `cleaned up` |
| `status_inferred` | boolean | `true` when the status is known only from messages and has not been reconciled |
| `waiting_for` | string or null | What it is waiting for, or why it is queued. A unit not started is queued only for a start condition its plan states (quoted), a conflict that makes rebasing a redo (described), or load (the measured numbers and computed capacity); never for a merge order or an upstream it can be cut from |
| `owed_by_me` | list | `{what, done}`: what this session still owes on it, such as an incremental review, a re-review, a post-merge check, or a report still to send, such as a remote CI verdict |
| `owed_to_me` | list | `{what, done}`: what another session owes this one on it, such as an answer to a question back or a ruling |
| `returned_items` | list | `{name, state}`: each returned item by its short name; `state` is `fixed`, `being fixed` or `not started` |
| `updated` | time | When the file was last written |

```json
{
  "schema_version": 4,
  "kind": "unit",
  "name": "config: fall back to defaults on truncation",
  "issue": 41,
  "task": null,
  "mode": "hosted",
  "landing": "train",
  "plan": ".workflow/config-truncation/plan.md",
  "plan_status": "dispatched",
  "plan_waits_for": null,
  "dispatcher": "architect-main",
  "engineer": "engineer-main",
  "branch": "feature/41-config-truncation-default",
  "pull_request": null,
  "tip": "9f3c2ab4d1e07c55a6b8f2e3d4c5b6a798e0f1a2",
  "status": "in review",
  "status_inferred": false,
  "waiting_for": "unit review",
  "owed_by_me": [{"what": "unit review", "done": false}],
  "owed_to_me": [],
  "returned_items": [],
  "updated": "2026-11-26T21:15:03+0800"
}
```

After a "ready to merge" that comes with a minor-item list, `status` stays
`in review` until the listed items are fixed, and becomes `approved` then.

Both roles use the same fields, so that the sessions can reconcile entry by
entry. The dashboard shows one status per unit and no disagreement between
sessions; the sessions settle those by reconciling.

## When to write

The ledger is written as things happen, before anyone is told, so that the
dashboard and the other session never lag behind the work.

1. A change of status is written in the same step that makes it, before any
   message, report or issue update about it: receiving a dispatch, starting a
   unit, sending it for review, receiving a verdict, boarding the train,
   landing, pushing, cleaning up, closing the issue. A step that changes an
   issue's state writes the matching ledger status in the same step; one is
   never done without the other.
2. What is owed is written when it arises and crossed off when it is done: a
   review asked for, a question back sent, a report still to send.
3. A thing that waits for the user goes into `for_user` when it arises, and a
   decision the session made on its own, as "Items for the user and decisions"
   defines one, into `decisions` when it is made.
4. At every periodic report and every alignment, the session compares its own
   open entries, the ones in its ledger directory and not in `archive/`, with
   the live state (`git`, the issue's state, CI) and corrects any that lag on
   the spot.

## Reconciling

The architect reconciles at every alignment, unit by unit, for the open units it
dispatched: the entries in its ledger directory, not those in `archive/`. Git is
read from `aligned.main` in `session.json` onward (`git log <aligned.main>..origin/<target branch>`),
plus the branches and worktrees that exist now; without `aligned`, from the latest
target-branch SHA the ledger records anywhere (such as a previous alignment noted in an
entry), and only where it records none, from the dispatch of the oldest open unit. When an alignment ends, `aligned` is set to
its time and the remote target branch it saw. Where the other session's entry for an open
unit is no longer in its directory, the architect looks for it in that session's
`archive/`, and only there.

| Compared | Against |
|---|---|
| `status` | the other session's `status`, the issue's state and the live git state (branch present, merged into the target branch, pushed) |
| `branch`, `tip`, `pull_request` | the other session's entry and `git rev-parse` of the branch |
| `owed_by_me` | the other session's `owed_to_me`, and the reverse |
| `returned_items` | the returned items the architect sent and their state |

- The live state prevails over any ledger: git, the issue's state and CI are
  what happened; the ledgers are records of it.
- Each session corrects only its own ledger. Where an entry disagrees with the
  live state, the session that wrote it corrects it. Where the two ledgers
  disagree and the live state does not settle it, the architect asks the
  engineer, which answers from the live state; each then corrects its own entry.
- A session never writes another session's ledger.
- A disagreement that keeps coming back is reported to the user as a process
  problem.

## Settling and archiving

An entry is settled when its unit or task is done and nothing about it can
still change:

1. `status` is `cleaned up`, and for a task, every unit of it is settled.
2. Its issue is closed.
3. `owed_by_me` and `owed_to_me` hold nothing open, and no returned item is open.
4. For the architect: a reconciliation has found the engineer's entry and the
   live state in agreement with it. For the engineer: the architect's entry for
   it is already in the architect's `archive/`.

At the end of an alignment (architect) or a periodic report (engineer), a
session moves each of its settled entries into its own `archive/`, unchanged.
In the same step it moves into `archive/history.json` the `for_user` items
marked done, and every decision made before its previous alignment (architect)
or periodic report (engineer). A decision needs only to be told, and it was told
when made, so it does not wait for its work to settle; a long-running task
would otherwise keep all its decisions in `session.json`. `history.json` is `{schema_version, for_user, decisions}`,
its lists holding items of the same shape as in `session.json`, newest last
(items archived under schema 3 keep their earlier shape).

An archived entry is never reconciled again, rewritten or moved back. An issue
reopened later gets a new entry in the ledger directory. Session start,
alignment, reconciliation and periodic reports read only the ledger directory
itself; `archive/` is read by the dashboard, and by reconciliation only to find
an open unit's counterpart.

## Dashboard

`scripts/ledger_dashboard.py` reads every session's ledger under a project and
shows them on one page. It also checks each file against the format above and
lists what does not conform.

```
python3 <this skill>/scripts/ledger_dashboard.py <project root>
python3 <this skill>/scripts/ledger_dashboard.py <project root> --serve
```

The first form writes a snapshot to `<project root>/.workflow/dashboard.html`.
The second serves a page on `127.0.0.1` that rereads the ledgers every few
seconds; `--host <address>` binds another address and `--port` another port
(default 3120; 0 picks a free one). The script only reads the ledgers; it never
changes them.

The page reads each session's ledger directory and its `archive/`. It puts
first what needs the user's decision: the open `for_user` items of every
session, each showing its `what` until opened. Then come the board of units, the tasks, every session's
`decisions` newest first, each a `what` line that opens to the rest, and the
sessions. Done units and decisions only grow,
so the page shows the latest of each, the 10 most recently done units and the
20 newest decisions, and folds the rest; the ledgers keep them all. A unit's card shows only its title until opened, and a card the user opened stays open as the live page rereads the ledgers. Issue and pull request numbers link
to the repository in hosted mode. Format problems are listed last, folded, for
the sessions to fix; disagreements between sessions are not shown, since the
sessions settle them by reconciling.

The page is served only when the user asks for it, and the session that started
it stops it when that session ends; it is not left running. It binds another
address than `127.0.0.1` only when the user asks to open it from another
machine, and then the address the user browses from, which the machine's local
memory may record. Anyone who can reach that address can read every ledger.
