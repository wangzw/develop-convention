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
├── train/                   engineer only: one file per segment not yet ended
├── breaks/                  engineer only: one file per breakage of a target branch not yet fixed
└── archive/
    ├── <issue number>.json  settled entries, moved here unchanged
    ├── train/               ended segments
    ├── breaks/              fixed breakages
    └── history/
        └── <YYYY-MM-DD>.json  for_user items dealt with and earlier decisions, archived that day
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
   calculate or estimate one. The dashboard reports an `updated` more than 5
   minutes later than the moment it reads the ledgers, and does not count it as
   a write.
5. Write a file whole each time you change it, and set `updated` in that same
   write to the time of the write, whatever else changed or did not: `updated`
   is the time of the file's last write, never the time of the last change of
   status, and never earlier than a time the file itself records.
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
| `schema_version` | number | `6` |
| `session` | string | The session's name as the user gave it (its Claude Code session name), not a messaging address such as `architect@host`; the same as the directory name |
| `role` | string | `architect` or `engineer` |
| `project` | string | The project's name |
| `interaction` | string | `interactive` or `unattended` |
| `interaction_log` | list | `{event, time, words}` each time the user puts the session into unattended mode or takes it out: `event` is `entered` or `exited`, `words` the user's exact words. Nothing else goes here; an engineer, always unattended, leaves it empty |
| `pre_authorizations` | list | `{words, source, scope, time}`: the exact words, where they come from, and what they cover. `source` is `user, in session` for the user's own words, the pre-authorization at session start included; `scope` says until when it holds (this session, this task, or until withdrawn), and a new session removes the entries whose scope has ended; an engineer writes `dispatcher <session name>, in the plan` or `dispatcher <session name>, in an answer` for what its architect granted. Such dispatcher grants are kept here too but are not pre-authorization; they never stand in for the session-start request |
| `repository` | string or null | In hosted mode, the repository as `<owner>/<name>`, for links to its issues and pull requests; `null` in local mode |
| `for_user` | list | `{time, issue, what, context, problem, options, recommendation, done}`: each thing that waits for the user, such as an action set aside for lack of authorization, a confirmation the session needs, or a permission rule to add, written as "Items for the user and decisions" says. `issue` is a number, a list of numbers for an item that holds up several units (such as a grouped block, "When a tool call is blocked" in SKILL.md), or `null`; `recommendation` is the option the session suggests and why; `done` turns `true` once the user has dealt with it |
| `decisions` | list | `{time, issue, what, context, problem, options, chosen, why, reversible, undo, authorization}`: each real choice the session made on its own, such as a speculative decision in unattended mode or a choice the plan left to it, recorded and written as "Items for the user and decisions" says. `chosen` is the option taken, `why` why it and not the others; `reversible` is `true` or `false`, `undo` says how to undo it, `authorization` names the grant it relied on, if any. A decision stands unless the user objects; there is no ratification step |
| `aligned` | object or null | `{time, main}`: when the session last aligned, and in `main` the SHA of the remote target branch at that moment (the field is named `main` whatever the target branch is called). The next alignment looks only at what came after it; `null` before the first alignment |
| `updated` | time | When the file was last written |

```json
{
  "schema_version": 6,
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

A session that serves several repositories has a `session.json` in each, with
its own `repository` and `aligned`; the session-level fields are kept only in
the home repository's (SKILL.md, "A session that serves several
repositories").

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

### Moving from earlier schemas

A session that finds its `session.json` at schema 5 moves to schema 6 at its
next alignment (architect) or periodic report (engineer). It sets
`schema_version` to 6 in `session.json`, in its open entry files, and in its
segment files not yet ended and breakage files not yet fixed, whose fields do
not change. It fills `depends_on`, `lands_after` and `blocked_on` in each open
entry from its plans and the current state, as "Entry files" defines them: the
architect from the start conditions and merge orders its plans state, the
engineer by copying `depends_on` and `lands_after` from the architect's entry
where that has moved already, else from the plan. Neither derives them from the
old `waiting_for` text with a script. Each cuts `waiting_for` and
`plan_waits_for` down to the rule in "Entry files", moving anything in them
worth keeping into the issue or a report first, and sets `status` to
`integrated` for a unit whose commits are in its integration branch but not yet
on the target branch. Files in `archive/` stay as they are, and history files
are written at schema 6. The dashboard reports each file outside `archive/`
still at schema 5.

A session that finds its `session.json` at schema 4 sets `schema_version` to 5
in it and in its open entry files, and adds `queue_entered` and `segment` to
each open entry: for a unit on the train, the time it entered the queue as the
ledger, train reports or messages show it, else `null`, and the segment that
holds it now. An engineer with a train running writes in the same step the
segment files of the segments not yet ended, and a breakage file for a target
branch broken now, from the live state, and then moves on from schema 5 as the
paragraph before says. Files in `archive/` stay as they are.

Schema 3 had `{time, issue, what, recommendation, done}` and
`{time, issue, what, why, reversible, undo, authorization}`. A session that
finds its `session.json` at schema 3 rewrites every `for_user` item not done
and every decision in `session.json` in the form above, removes the decisions
that do not meet the test above, since they were told when made, and then moves
on from schema 4 as the paragraph before says. Context the ledger, plans, issues
and messages no longer show is written as unknown, not guessed. The earlier
items in the history files stay unchanged.

## Entry files

One file per task and per unit, named `<issue number>.json`.

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `6` |
| `kind` | string | `task` or `unit` |
| `name` | string | The task's or unit's name |
| `issue` | number | Its issue number; the same as the file name |
| `task` | number or null | For a unit of a task with several units, that task's issue number |
| `mode` | string | `local` or `hosted` |
| `landing` | string | `train` or `platform` |
| `plan` | string or null | The path of the plan file |
| `plan_status` | string or null | `unwritten`, `drafting`, `outline only`, `written not dispatched` or `dispatched` |
| `plan_waits_for` | string or null | For a plan not yet written or dispatched: the probe, ruling or unit it waits for, in one sentence of at most 200 characters, under the same rules as `waiting_for` |
| `dispatcher` | string or null | The session name of the architect that dispatched it |
| `engineer` | string or null | The session name of the engineer it was dispatched to |
| `branch` | string or null | The work branch. It keeps the name after the branch is deleted; `status` says whether the branch still exists |
| `pull_request` | number or null | The number of the unit's open pull request: in platform mode its pull request, and with the merge train a pull request opened on the work branch, such as a draft to run the remote CI; `null` when there is none |
| `tip` | string or null | The tip SHA, verbatim from `git rev-parse` |
| `status` | string | `queued not started`, `implementing`, `in review`, `fixing`, `approved`, `on the train`, `integrated`, `merged` or `cleaned up`. `integrated` holds while the unit's commits are in its integration branch and that branch has not landed on the target branch, including while that branch is in the merge queue. `merged` is only for the target branch: it holds from the push of the target branch until the unit's worktree and branch are gone, `cleaned up` from then on, whether or not its issue is closed yet. A unit cleaned up while `integrated`, as `references/engineer.md` step 8 has it, goes straight to `cleaned up` when its integration branch lands |
| `status_inferred` | boolean | `true` when the status is known only from messages and has not been reconciled |
| `depends_on` | list | `{issue, until, items}` for each unit this one waits for, from the start conditions its plan states. `issue` is that unit's issue number; `until` is `merged` (its commits are on the target branch), `integrated` (they are in its integration branch) or `approved` (its dispatcher has said "ready to merge"); `items` names the work items of this unit that wait, or is `null` when the whole unit waits. The architect fills it when it dispatches the unit, and the engineer's entry copies it. A merge order is not a dependency and goes into `lands_after`; the order of boarding the train is not one either, and is recorded only in the segment files |
| `lands_after` | list | The issue numbers of the units this one must land after: an order of landing that does not hold back the start. "#312 lands before #311" gives #311 `[312]` |
| `blocked_on` | string or null | Who or what the unit waits on now: `architect`, `engineer`, `user`, `train`, `ci`, `dependency` (a unit in `depends_on` has not reached its `until`), `load` or `conflict` (queued for load or for a conflict that makes rebasing a redo). `null` when nothing blocks it and it is being worked on |
| `waiting_for` | string or null | One sentence of at most 200 characters naming the concrete thing `blocked_on` and `depends_on` cannot carry: which CI run, which review round, question back, ruling or review Workflow, what the user is to decide, the measured load numbers and computed capacity, the start condition quoted from the plan where it names no unit, or the conflict described. `null` when `depends_on` says it all (`blocked_on` is `dependency`) or nothing blocks it. Rewritten when the wait changes, never appended to; progress notes, evidence, review findings and history go into reports, issues and review files, never here. A unit not started is queued only for a start condition its plan states, a conflict that makes rebasing a redo, or load; never for a merge order or an upstream it can be cut from |
| `owed_by_me` | list | `{what, done}`: what this session still owes on it, such as an incremental review, a re-review, a post-merge check, or a report still to send, such as a remote CI verdict |
| `owed_to_me` | list | `{what, done}`: what another session owes this one on it, such as an answer to a question back or a ruling |
| `returned_items` | list | `{name, state}`: each returned item by its short name; `state` is `fixed`, `being fixed` or `not started` |
| `queue_entered` | time or null | When the work branch entered the merge queue, or the platform's: set when it enters, kept while it returns to waiting, set again when it enters anew after an ejection or a drop. For a unit of an integration group it is when the integration branch entered, recorded in each unit entry of the group. `null` before it enters, and always in the architect's entries |
| `segment` | string or null | The train branch of the segment that holds the work branch now, for a unit of an integration group the segment that holds the integration branch; `null` while it waits or is not in the queue. Always `null` in the architect's entries |
| `updated` | time | When the file was last written, set at every write |

```json
{
  "schema_version": 6,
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
  "depends_on": [],
  "lands_after": [],
  "blocked_on": "architect",
  "waiting_for": "Unit review of tip 9f3c2ab, the first round.",
  "owed_by_me": [{"what": "unit review", "done": false}],
  "owed_to_me": [],
  "returned_items": [],
  "queue_entered": null,
  "segment": null,
  "updated": "2026-11-26T21:15:03+0800"
}
```

`on the train` holds from entering the merge queue until landing, the time
spent waiting included; `segment` says whether the work branch is in a segment
or waiting. The units of an integration group keep `integrated` while their
integration branch is in the queue, with `queue_entered`, `segment` and
`blocked_on` `train` written in each of their entries as for a unit on the
train, so that a unit depending on one of them as `integrated` stays met.

A unit whose plan says it starts once #240 is in its integration branch, and
whose end-to-end tests work item waits for #217 to land, is dispatched with:

```json
{
  "depends_on": [
    {"issue": 240, "until": "integrated", "items": null},
    {"issue": 217, "until": "merged", "items": "end-to-end tests"}
  ],
  "lands_after": [],
  "blocked_on": "dependency",
  "waiting_for": null
}
```

Once #240 is integrated, the engineer starts the other work items and sets
`blocked_on` to `null` in the same step; the end-to-end tests item still waits
for #217, which `depends_on` keeps saying. `blocked_on` and `waiting_for` change
in the same write as what blocks the unit; `depends_on` and `lands_after`
change only when the plan's start conditions or merge order do.

After a "ready to merge" that comes with a minor-item list, `status` stays
`in review` until the listed items are fixed, and becomes `approved` then.

Both roles use the same fields, so that the sessions can reconcile entry by
entry. The dashboard shows one status per unit on its card, and lists an issue
whose status the two sessions record differently among the problems; the
sessions settle it by reconciling.

## Train files

The engineer that runs merge trains also keeps a file for each segment, under
`train/`, and one for each breakage of a target branch, under `breaks/`. They
show what the train is doing while it does it, which a train report, written
when a train ends, cannot; the dashboard draws the train and computes its
metrics from them. The architect keeps neither.

### Segment files

`train/<train branch>.json`, the train branch's name with each `/` written as
`__`, such as `train__main__20261204-013005.json`. A part checked during
bisection and an urgent change each have a train branch, and so a file, of their
own. Under the platform's merge queue there is one file for each group the
platform checks, named after the branch it checks, such as
`gh-readonly-queue/main/pr-81-<sha>` on GitHub.

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `6` |
| `target` | string | The target branch |
| `train_branch` | string | The train branch, or the branch the platform checks |
| `kind` | string | `segment`, `bisection part`, `urgent change` or `platform` |
| `split_from` | string or null | For a bisection part, the train branch of the segment it was split from |
| `units` | list | `{issue, branch, tip}` for each work branch, in stacking order; `tip` is the work branch's tip as it boarded. An integration branch has one item for each unit of its group, each with the integration branch's name and tip; they stay together as one work branch, and each unit gets its own outcome |
| `base` | string | The SHA the segment starts from |
| `head` | string or null | The SHA at its end once its work branches are stacked |
| `status` | string | `checking`, `passed`, `failed`, `bisecting`, `landed`, `bisected` or `voided`, as below |
| `runs` | list | `{what, link, started, ended, verdict}` for each run and rerun on it: `what` is `full run`, `skipped` where content that already passed is not run again, or names the job or test rerun; `link` is the run's URL or the path of its local log; `verdict` is `pass` or `fail` as judged by the merge queue's "Failures that do not count", `null` until judged |
| `failures` | list | `{test, kind, evidence, issue}` for each failing test or job as judged: `kind` is `infrastructure`, `known intermittent`, `new intermittent` or `counts`; `evidence` is the basis for the judgement; `issue` is the intermittent test's issue number, or `null` |
| `outcomes` | list | `{issue, outcome, why}` for each work branch once it leaves the segment: `outcome` is `landed`, `ejected`, `dropped` or `returned to waiting`. A bisected segment gives each of its work branches' final outcome, those landed through its parts included; the metrics count a landing in the segment or part that landed it, and every other outcome in the segment that was bisected, not in its parts |
| `built` | time | When the segment was built |
| `ended` | time or null | When it landed, finished bisecting or was voided |
| `updated` | time | When the file was last written |

| `status` | Means |
|---|---|
| `checking` | Its run, or a rerun, is going on |
| `passed` | It passed and waits for the segments in front of it |
| `failed` | Its run failed; its failures are being judged, or it waits for the segments in front of it. Never final: it moves on to `checking` for a rerun, `bisecting`, `bisected` or `voided` |
| `bisecting` | Its parts are being checked; their own files show how |
| `landed` | The target branch was fast-forwarded to it and pushed. It has ended |
| `bisected` | Bisection ended; `outcomes` says where each work branch went. A one-branch segment whose failure is judged its own ends here too, with its branch ejected. It has ended |
| `voided` | It was given up and its work branches returned to waiting. It has ended |

The write that sets `ended` also sets one of the ended statuses, and the
reverse: a segment never has `ended` filled in under `checking`, `passed`,
`failed` or `bisecting`, nor an ended status with `ended` null, and a segment
in `archive/train/` has ended. The dashboard reports a file that breaks this.

```json
{
  "schema_version": 6,
  "target": "main",
  "train_branch": "train/main/20261204-013005",
  "kind": "segment",
  "split_from": null,
  "units": [
    {"issue": 61, "branch": "feature/61-route-table-cache", "tip": "4b1d0e9c2a7f63e815d40c9b7a2e1f0d3c5b6a78"},
    {"issue": 66, "branch": "fix/66-peer-timeout-retry", "tip": "c0e7a5d3b19f2468ae0b1c3d5e7f9a1b2c3d4e5f"}
  ],
  "base": "8da2e6120975e75b0934c9b8b9c9fb6efcbcfb2a",
  "head": "f3a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7",
  "status": "landed",
  "runs": [
    {"what": "full run", "link": ".workflow/tmp/train-20261204-013005/gate.log", "started": "2026-12-04T09:30:12+0800", "ended": "2026-12-04T09:48:40+0800", "verdict": "pass"}
  ],
  "failures": [
    {"test": "TestPeerReconnect", "kind": "known intermittent", "evidence": "Neither work branch changes the test or the reconnect code", "issue": 52}
  ],
  "outcomes": [
    {"issue": 61, "outcome": "landed", "why": "Segment passed"},
    {"issue": 66, "outcome": "landed", "why": "Segment passed"}
  ],
  "built": "2026-12-04T09:30:05+0800",
  "ended": "2026-12-04T09:49:31+0800",
  "updated": "2026-12-04T09:49:31+0800"
}
```

### Breakage files

`breaks/<target branch>__<UTC time>.json`, written as a segment file's name
is, with the time the breakage was found, such as `breaks/main__20261204-021500.json`.

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `6` |
| `target` | string | The target branch |
| `since` | time | When a failure that counts was found on it |
| `failing` | list | The failing jobs and tests, each a string |
| `last_passed` | string or null | The last commit of the target branch whose checks passed |
| `fix` | number or null | The issue of the unit that fixes it, once dispatched |
| `how` | string or null | `fix forward` or `revert`, once the dispatcher has said |
| `fixed` | time or null | When the checks on the target branch passed again |
| `updated` | time | When the file was last written |

## When to write

The ledger is written as things happen, before anyone is told, so that the
dashboard and the other session never lag behind the work.

1. A change of status is written in the same step that makes it, before any
   message, report or issue update about it: receiving a dispatch, starting a
   unit, sending it for review, receiving a verdict, boarding the train,
   landing, pushing, cleaning up, closing the issue. A step that changes an
   issue's state writes the matching ledger status in the same step; one is
   never done without the other. A change in what blocks a unit is written the
   same way, `blocked_on` and `waiting_for` together, rewritten whole.
2. What is owed is written when it arises and crossed off when it is done: a
   review asked for, a question back sent, a report still to send.
3. A thing that waits for the user goes into `for_user` when it arises, and a
   decision the session made on its own, as "Items for the user and decisions"
   defines one, into `decisions` when it is made.
4. A segment file is written by whoever runs the train, at each change and
   before reporting it: building the segment, a run or rerun starting and
   ending, each failure judged, splitting off a part, landing once the push is
   done, voiding, and each work branch's outcome. The unit's `segment` changes
   in the same step. Under the platform's merge queue the engineer writes the
   files from the platform's state, at each periodic report and whenever it
   learns of a change. A breakage file is written when a failure on the target
   branch is found to count, and updated when the fix is dispatched, when it
   lands and when the checks pass again.
5. At every periodic report and every alignment, the session compares its own
   open entries, the ones in its ledger directory and not in `archive/`, and
   the engineer also its open segment and breakage files, with the live state
   (`git`, the issue's state, CI, the train's branches and runs) and corrects
   any that lag on the spot. It then writes `session.json`, if only its
   `updated`, even when nothing else changed: a session that writes nothing for
   three of its periods while it has open work is shown on the dashboard as
   possibly stuck, held by a prompt or a hung call.

## Reconciling

The architect reconciles at every alignment, unit by unit, for the open units it
dispatched: the entries in its ledger directory, not those in `archive/`. Git is
read from `aligned.main` in `session.json` onward (`git log <aligned.main>..origin/<target branch>`),
plus the branches and worktrees that exist now; without `aligned`, from the latest
target-branch SHA the ledger records anywhere (such as a previous alignment noted in an
entry), and only where it records none, from the dispatch of the oldest open unit. When an alignment ends, `aligned` is set to
its time and the remote target branch it saw. Where the other session's entry for an open
unit is no longer in its directory, the architect looks for it in that session's
`archive/`, and only there. A session that serves several repositories
reconciles each one on its own at the same alignment, from that repository's
`aligned`, and settles and archives in each, including a repository with no
open entry, where only the settling and the remote are left to check.

| Compared | Against |
|---|---|
| `status` | the other session's `status`, the issue's state and the live git state (branch present, merged into the integration branch or the target branch, pushed) |
| `depends_on`, `lands_after`, `blocked_on` | the plan's start conditions and merge order, the other session's entry, and the status of each unit depended on |
| `branch`, `tip`, `pull_request` | the other session's entry and `git rev-parse` of the branch |
| `owed_by_me` | the other session's `owed_to_me`, and the reverse |
| `returned_items` | the returned items the architect sent and their state |

The train is reconciled at the same alignment, from the files, not a listing:
read every file in the engineer's `train/` and `breaks/` and compare each
segment that has not ended against the live state. Its train branch still
exists (locally or on the remote); its `outcomes` do not yet cover every unit;
its units' entries name it in `segment`. A segment that fails any of these has
in fact ended or moved on, and the engineer is told to correct the file. The
dashboard's list of problems for both ledgers is empty after every alignment;
any item on it is handled the same way.

The remote is reconciled at the same alignment, from `git ls-remote --heads origin`
and, in hosted mode, `gh pr list --state open`. A work branch, or a branch named
`probe/<issue number>-…`, belongs to the unit whose issue number its name
carries, and a pull request to the unit of its head branch. One whose unit is
`cleaned up` or has no open entry in any ledger, and a train branch whose
segment has ended, is left over: the engineer is told to clean it up as
`references/engineer.md`, step 8, says. A branch that maps to no issue and is
not a long-lived branch is asked about.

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
In the same step it moves into `archive/history/<date>.json`, `<date>` being
the day of this step as `date +%F` gives it, the `for_user` items marked done
and every decision made before its previous alignment (architect) or periodic
report (engineer). A decision needs only to be told, and it was told when made,
so it does not wait for its work to settle; a long-running task would otherwise
keep all its decisions in `session.json`. A history file is
`{schema_version, for_user, decisions}`, its lists holding items of the same
shape as in `session.json`, newest last (items archived under schema 3 keep
their earlier shape). The step adds to the file of its own day, creating it if
needed, and never rewrites the file of an earlier day; one file per day keeps
each write small however long the project runs.

A session that finds a single `archive/history.json`, the layout before daily
files, splits it once: each item goes into the file of the day in its own
`time`, in the same order, each file with `schema_version` 6, and then
`history.json` is deleted. The dashboard lists such a file as a problem until
then.

In the same step the engineer moves each segment file whose segment has ended
into `archive/train/`, and each breakage file with `fixed` set into
`archive/breaks/`, unchanged.

An entry is archived only once its `status` is `cleaned up`; an entry archived
with any other status shows a stale state for good, and the dashboard reports it
as a format problem. That is one of the two exceptions to what follows: once its issue
is closed and, for a task, its units are settled, the session that wrote it sets
its `status` to `cleaned up` and its `updated`, in `archive/`, and changes
nothing else. The other: where the dashboard reports a field of an archived file,
whether an entry, a segment file or a breakage file, as having a value that is
not allowed, such as a run's `verdict` written as `passed`, the session that
wrote it corrects that value to the one meant, sets `updated`, and changes
nothing else. A file in `archive/` written at an earlier schema is not such a
case: it stays at that schema. Otherwise an archived entry is never reconciled again, rewritten or moved back. An issue
reopened later gets a new entry in the ledger directory. Session start,
alignment, reconciliation and periodic reports read only the ledger directory
itself; `archive/` is read by the dashboard, and by reconciliation only to find
an open unit's counterpart.

## Dashboard

`scripts/ledger_dashboard.py` reads every session's ledger under a project and
shows them on one page. It also checks each file against the format above and
lists what does not conform, and computes the merge train's metrics from the
segment and breakage files.

```
python3 <this skill>/scripts/ledger_dashboard.py <project root>...
python3 <this skill>/scripts/ledger_dashboard.py <project root>... --serve
python3 <this skill>/scripts/ledger_dashboard.py <project root>... --trains
```

It takes one project root or several, for sessions that serve several
repositories; with none it reads the current directory. Given several, it shows
them on one page: every unit, task, item, decision, session, merge train and
problem is marked with its project, named after the root's directory (with as
many parent directories as it takes to tell two apart), issue and pull request
numbers link to that project's repository, and the same issue number in two
projects makes two cards. Given one, the page carries no such marks. The first
form writes a snapshot to the first root's `.workflow/dashboard.html`.
The second serves a page on `127.0.0.1` that rereads the ledgers every few
seconds; `--host <address>` binds another address and `--port` another port
(default 3120; 0 picks a free one). The third prints the merge trains and their
metrics as JSON, for periodic reports and alignments. The script only reads the ledgers and lists the
remote; it never changes anything.

The page reads each session's ledger directory and, of its `archive/`, only
what ended in the last 7 days, so that what it reads and sends does not grow
with the project's history: archived entries written in that time, together
with the archived counterparts of open entries, the archived task of an open
unit and the archived units of any task it shows; history files of those days,
and of earlier days, newest first, until it has the 10 newest decisions; ended
segments and fixed breakages of those days. Older files stay in `archive/`,
unread; files it reads are checked as below. It lists an
`archive/history.json` still in the layout before daily files as a problem, and
a file in `archive/history/` not named after a day. It puts
first what needs the user's decision: any session that may be stuck, having
written nothing for longer than three of its periods (30 minutes for the
engineer, 180 for the architect) while it has open work, and the open
`for_user` items of every session, each showing its `what` until opened. A
session silent for over a day is taken to be gone and left out of the list of
sessions, which says how many it leaves out and shows how long ago each listed
session last wrote; its entries and problems are still shown. A unit that an
open `for_user` item names is marked as waiting for the user on its card, with
how long it has waited. Then comes the merge train,
then the board of units, with `integrated` units among those ready to land and
above it the open units counted by `blocked_on`, then the dependency view, the
tasks, every session's
`decisions` newest first, each a `what` line that opens to the rest, and the
sessions. Each column of the board shows 5 units, the done column the 5 most
recently done, and folds the rest; decisions only grow, so the page shows the
10 newest and folds the rest; the ledgers keep them all. Where both sessions have an entry for the same issue, a card shows the status
of an open entry before an archived one, the engineer's among open entries and
the one written last among archived ones. An opened card shows each `depends_on`
as the issue with its `until`, such as "#240 (integrated)", marked as met or not,
each `lands_after` as "lands after #312", likewise marked, the `blocked_on`
value and, below it, `waiting_for`. Whether a dependency is met the script works
out from every ledger of the project, the archived entries included: a unit
depended on until `merged` is met once it is `merged` or `cleaned up` in any
of them, or archived; until `integrated`, once it is `integrated`, `merged` or
`cleaned up`; until `approved`, once it is `approved` or any status after it.
The dependency view lists the open units that wait on another open unit as an
indented tree: a unit that waits on no open unit at the top, and under each
unit those that wait on it, so that each chain shows the unit it is stuck on at
its top. A unit that waits on several appears under each, marked with the
others. A unit's card shows only its title until opened, and a task only its name, status and how many of its units are done, opening to the list of its units; what the user opened stays open as the live page rereads the ledgers. Issue and pull request numbers link
to the repository in hosted mode. The merge train shows, for each target branch, whether it is broken and since
when, its segments not yet ended in order, each with its work branches, status
and how long it has been checked, the work branches waiting and for how long,
and the segments that ended most recently. A segment opens to its runs,
failures and outcomes. Next to it stand the metrics, for the last 24 hours and
the last 7 days, counting segments by when they ended:

- the time from entering the queue to landing, median and 90th percentile, from
  each landed unit's `queue_entered`;
- the run time, median of each segment's first full run;
- the first-pass rate: of the segments, urgent changes and platform groups whose
  first full run has a verdict, the share that passed;
- bisections, voided segments, and work branches ejected, dropped and returned
  to waiting;
- failing tests and jobs by kind;
- breakages found, and the median time from `since` to `fixed`.

The counts of work branches and segments landed are in the `--trains` output,
for the engineer's periodic report, but not on the page. The metrics come only
from the files, so anyone can check them; no session writes a metric. Format problems are listed last, folded, for
the sessions to fix, together with what is left over on the remote as
"Reconciling" defines it: the remote's branches from `git ls-remote --heads
origin` and, where any entry is hosted, its open pull requests from `gh pr list`,
listed at most every 5 minutes on the live page, and a listing that fails is
listed too. Among the problems are also a file outside `archive/` written at an
earlier schema; a `waiting_for` or `plan_waits_for` longer than 200 characters,
with its length; a unit whose dependencies have all reached their `until`
while its `blocked_on` is still `dependency`, which can proceed; a unit
`approved` and ready but not in the merge queue: its `returned_items` all
`fixed` or none, its dependencies all met, and `queue_entered` still `null`,
judged from open entries only and listed once per issue, under the engineer's
ledger where both sessions hold it, since the engineer boards it; and an issue
whose status two sessions of the project record differently, with both values
and each entry's `updated`.

The page is served only when the user asks for it, and the session that started
it stops it when that session ends; it is not left running. It binds another
address than `127.0.0.1` only when the user asks to open it from another
machine, and then the address the user browses from, which the machine's local
memory may record. Anyone who can reach that address can read every ledger.
