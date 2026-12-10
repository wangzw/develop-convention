---
name: commit-convention
description: Commit message convention for any repository (Conventional Commits format, types, scopes, content, commit hygiene). Project scopes and type notes come from the CLAUDE.md "Commit Convention" section, whose structure this skill defines; it reports and drafts that section when missing or incomplete. Use when creating a commit or writing a commit message.
when_to_use: Before git commit, when writing or amending a commit message, splitting work into commits, or rebasing or merging a branch.
---

# Commit Message Convention

## Which convention applies

1. A repository with its own non-Conventional-Commits convention (a contributing guide that prescribes another format, or a recent history written consistently in another style such as `subsystem: description`) keeps its own format, types, scopes and language; the rest of this skill applies. Draft no section there.
2. Otherwise Conventional Commits with the project section (this skill's project half, not case 1), which wins on conflict. A compatible commitlint-like config adds hard limits on types, scopes and lengths.

## Project section

Read it before writing a message. English, under `## Commit Convention`, subsections in this order:

| Subsection | Required | Content |
| --- | --- | --- |
| `### Scopes` | yes | One item per scope: name and where that part lives; where membership is defined elsewhere (module table, workspace manifest), name that authority instead of a list. Includes the cross-cutting and repository-configuration scopes. |
| `### Types` | no | Deviations from the type table only: the default type (when no more specific one applies), an unused, redefined or added type. |
| `### Rules` | no | Repository-only rules, e.g. a non-English commit language, a non-default target branch, or closing keywords in issue references. |

Only repository-specific commit-message content: no restated skill rule, example messages, empty optional subsection or checks (those go in workflow docs).

````markdown
## Commit Convention

Supplements the `commit-convention` skill.

### Scopes

- `<scope>`: `<path>`
- `<cross-cutting scope>`: cross-cutting changes
- `repo`: repository-level configuration
````

### Missing or incomplete section

Only in a repository the user maintains; otherwise follow its history's style and write nothing to `CLAUDE.md` (if unclear, ask once). Before each commit, check the section has `### Scopes` with a scope fitting the change. A change adding, renaming or removing a part updates `### Scopes` in the same commit without asking. For a pre-existing gap:

1. Tell the user; never change the section silently.
2. Draft from this repository only: scopes from top-level package/module/directory names and `git log`; type deviations and rules only where the repository shows them (e.g. no `feat` in a docs-only repository).
3. Show the draft; for a rejected value, ask what it should be. Write the agreed version to the existing `CLAUDE.md` in its own commit, before the prompting commit.
4. If the user declines or cannot be asked, commit with the draft plus any corrections, report the section still missing, and do not raise it again this session.

Where the session takes its decisions from a dispatcher rather than the user (an engineer under `develop-workflow`), "the user" in this skill is that dispatcher.

## Language

English unless the project section says otherwise, whatever the documents' language. Identifiers, paths, protocol fields and product names keep exact spelling; use the glossary's registered English term rather than a fresh translation.

## Commit boundaries

Decide content first, then type and scope; they label the header's goal, not each edit (a feature fixing a related defect on the way is `feat`).

- **One task, one commit by default.** A task is one piece of requested work (feature, fix, review pass over one subject). All work for it goes in, however many files or parts: needed refactoring, related fixes, several decisions toward one goal. Work the header does not describe is another task.
- **Split only when** work is unrelated and merely happened alongside; the user asks for a piece alone; it fixes released behaviour in a repository releasing from history (release branches or type-generated changelog); a bulk mechanical change (repository-wide rename, reformat) would bury a substantive one; or work was planned as separately reviewed and landed units (each a task; under `develop-workflow`, a unit).
- **Planned work items commit one by one.** When the plan for a task divides it into work items (under `develop-workflow`, reviewed by commit range), the default is one commit per work item, each a task for the rules here. Squashing them into one commit when the change lands is also allowed.
- **Never split by scope or by decision count.** When in doubt, do not split.
- **Every commit leaves the repository consistent** on top of its predecessors, with a header that makes sense alone; if a split piece cannot, do not split. Current-state material the change makes stale (callers, tests, documents, indexes) is updated in the same commit; a rename reaches every occurrence, a leftover is a defect, not a follow-up. Historical records (released changelog entries, superseded decision records, applied migrations) and generated files stay unchanged.
- With architecture decision records, replacing or reversing a recorded decision revises or removes its record in the same commit; a new decision adds a record in the same commit only when the project's documentation standard calls for one.

## Format

```text
<type>(<scope>[,<scope>...])[!]: <description>

[optional body]

[optional footer(s)]
```

- **Header**: required, one line, aim for ≤72 characters (a guideline; never sacrifice clarity to it).
- **Description**: imperative, lowercase start, no trailing period ("reject …", not "rejected"/"rejects"); acronyms and identifiers keep their casing. Never generic ("update docs", "fix typo", "fix bug", "misc changes"); a multi-decision header names the common goal concretely.
- **Body**: problem, decision(s) and cost, each decision stated. Expected for a substantive change; a change confined to one obvious line may omit it.
- **Footer**: `BREAKING CHANGE:`, issue references, other durable external identifiers, `Co-authored-by:` for a human. An identifier the reasoning relies on goes in the body at that sentence.
- **Issue references** (required): when the commit does work an issue on the repository's hosting platform asks for (the issue the task came with, or the number in a `<type>/<number>-…` branch name), the footer cites each such issue on its own line, `Refs: #<number>` (`Refs: <owner>/<repo>#<number>` for another repository). A closing keyword (`Closes #<number>`) only where the project section's `### Rules` asks for it: the platform closes the issue when the commit reaches the default branch, and closing belongs to the project's issue workflow. Never cite a local issue file's number (an issue kept as a file rather than on a platform), an issue the commit does not work on, or an invented one; no such issue, no reference.
- **Breaking** (removing, renaming or changing the meaning of what a consumer depends on: API, protocol field, configuration key, documented contract): `!` after the scope and a `BREAKING CHANGE:` footer saying what a consumer must do.

## Types

| Type | When to use |
| --- | --- |
| `feat` | New capability or behaviour. |
| `fix` | Correcting wrong behaviour. |
| `docs` | Documentation content only, including corrections; a new document is `docs`, not `feat`. |
| `refactor` | Restructuring without changing behaviour or what a document asserts. |
| `perf` | Performance, no behaviour change. |
| `style` | Formatting only; no behaviour or meaning change. |
| `test` | Adding or updating tests or checks. |
| `chore` | Repository configuration, tooling, dependencies. |
| `revert` | Undoing a commit; repeat its scope and description, body gives its hash and why. |

## Scopes

Valid scopes come from `### Scopes`. Choose by where the decision or behaviour change lives (with several decisions, the header's goal), not by touched files; listed paths are not a file-to-scope lookup.

- Edits only keeping other files consistent get no scope: glossary entry, index, roadmap line, caller, the decision record documenting the change. A scope naming such a shared file is used only when the change is about it.
- **Scope is required**: one to three per commit; when the change concerns two or three parts equally, list each, comma-separated, no spaces, alphabetical: `fix(scheduler,worker): …`. The cross-cutting scope stands alone: more than three parts, or the repository as a whole (e.g. one rule applied everywhere).

## Content constraints

Say what the change decides and why, for a later `git log` reader; never narrate the process.

1. Nowhere in the message: finding IDs (`P3-…`, "reviewer finding …"), round names, plan states or review dispositions (`VERIFIED`, `NEEDS_FOLLOWUP`), or a working document (plan, review record, ledger) cited as authority. Citing a decision record or registered reference by identifier, a hosted issue as "Issue references" says, or naming a file the commit changes, is fine.
2. No module biography, process history (review rounds, follow-up markers), earlier drafts, or what it was copied or adapted from. Evidence a correction is right (source version, measured result) and one sentence of "before this change" context are fine.
3. Numbers describing this diff ("from four to six") are fine; numbers describing state outside the diff ("N modules now …") are not.

## Verify, fix, history

1. **Verify before the change lands**: the checks the repository tells contributors to run before a commit, and those of skills governing the changed files, pass on what lands. A workflow that runs the checks the project sets once on the final head (as `develop-workflow`'s merge train does) meets this for the commits before it. Warnings are failures to investigate. Render every diagram in a changed document.
2. **A defect fix carries a test reproducing it** (fails before, passes after). For a failure that occurs only intermittently, the test is run repeatedly: it fails in some rounds before the fix and in none of at least as many rounds after, and the body states both counts. Exemption only where such a test cannot be written: the body states why it cannot, what was wrong and the evidence the fix is right, and a person, or under `develop-workflow` the architect who dispatched the work, confirms the exemption before the commit lands.
3. **Keep the target branch linear.** The target branch is the long-lived branch a change lands on: the default branch unless the project section names another. An integration branch (one collecting several units that land together) is not a target branch: it is an unmerged branch for the curation rules below, and is deleted once it has merged into the target. Locally rebase onto the target and `git merge --ff-only`, never a merge commit. Where the repository lands through a merge queue or merge train (`develop-convention`), changes land only through it and this fast-forward is its last step; pull-request repositories use their own merge method.
4. **A commit created at landing** (a squash merge, or a queue squashing a branch) gets a message in this skill's format; for a pull request, its title is written as the header.
5. **Curate before merging.** On an unmerged branch, a correction to an earlier commit is `git commit --fixup=<sha>` or a tip amend, never standalone, folded with `GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash <target>` before merging (git before 2.44 ignores `--autosquash` without `-i`). A fixup is not a split and the split reasons do not govern it: a review pass correcting two unmerged commits is a fixup to each.
6. **Never rewrite commits on the target branch**, tip included; correct a published commit with a new commit.
