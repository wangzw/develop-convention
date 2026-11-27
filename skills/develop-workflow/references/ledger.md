# Ledger

Each session keeps its own ledger, so that several architects and engineers
never write to the same file. A ledger is a directory of small JSON files rather
than one document, so that a page can read the files and show where every task
and unit stands. The format below is fixed: the dashboard and other sessions
rely on it.

## Layout

```
.workflow/ledgers/<session name>/
├── session.json           one per session
└── <issue number>.json    one per task and per unit
```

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

## session.json

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `1` |
| `session` | string | The session's name as the user gave it (its Claude Code session name), not a messaging address such as `architect@host`; the same as the directory name |
| `role` | string | `architect` or `engineer` |
| `project` | string | The project's name |
| `interaction` | string | `interactive` or `unattended` |
| `interaction_log` | list | `{event, time, words}` each time the user puts the session into unattended mode or takes it out: `event` is `entered` or `exited`, `words` the user's exact words. Nothing else goes here; an engineer, always unattended, leaves it empty |
| `pre_authorizations` | list | `{words, source, scope, time}`: the exact words, where they come from, and what they cover. `source` is `user, in session` for the user's own words, the pre-authorization at session start included; `scope` says until when it holds (this session, this task, or until withdrawn), and a new session removes the entries whose scope has ended; an engineer writes `dispatcher <session name>, in the plan` or `dispatcher <session name>, in an answer` for what its architect granted |
| `updated` | time | When the file was last written |

```json
{
  "schema_version": 1,
  "session": "architect-main",
  "role": "architect",
  "project": "peers",
  "interaction": "unattended",
  "interaction_log": [
    {"event": "entered", "time": "2026-11-26T20:02:11+0800", "words": "进入无人值守模式"}
  ],
  "pre_authorizations": [
    {"words": "发 Issue、评论我都预先授权了", "source": "user, in session", "scope": "file, edit and comment on issues", "time": "2026-11-26T20:02:40+0800"}
  ],
  "updated": "2026-11-26T20:02:40+0800"
}
```

## Entry files

One file per task and per unit, named `<issue number>.json`.

| Field | Type | Holds |
|---|---|---|
| `schema_version` | number | `1` |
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
| `tip` | string or null | The tip SHA, verbatim from `git rev-parse` |
| `status` | string | `queued not started`, `implementing`, `in review`, `fixing`, `approved`, `on the train`, `merged` or `cleaned up` |
| `status_inferred` | boolean | `true` when the status is known only from messages and has not been reconciled |
| `waiting_for` | string or null | What it is waiting for, or why it is queued. For load, the measured numbers |
| `owed_by_me` | list | `{what, done}`: what this session still owes on it, such as an incremental review, a re-review, a post-merge check, or a report still to send, such as a remote CI verdict |
| `owed_to_me` | list | `{what, done}`: what another session owes this one on it, such as an answer to a question back or a ruling |
| `returned_items` | list | `{name, state}`: each returned item by its short name; `state` is `fixed`, `being fixed` or `not started` |
| `updated` | time | When the file was last written |

```json
{
  "schema_version": 1,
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

Both roles use the same fields, so that one page can put an architect's and an
engineer's view of a unit side by side and show where they disagree.

## Dashboard

`scripts/ledger_dashboard.py` reads every session's ledger under a project and
shows them on one page: the sessions, what needs attention, a board of units by
status, and the tasks. It also checks each file against the format above and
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

The page is served only when the user asks for it, and the session that started
it stops it when that session ends; it is not left running. It binds another
address than `127.0.0.1` only when the user asks to open it from another
machine, and then the address the user browses from, which the machine's local
memory may record. Anyone who can reach that address can read every ledger.
