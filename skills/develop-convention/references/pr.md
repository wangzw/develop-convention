# Pull requests

This file applies only in platform mode, where the repository uses the hosting
platform's merge queue. In train mode no pull request is opened per work branch;
see `merge-queue.md`.

Acceptance and delivery are defined in `issue.md`. Work-branch naming is in
`SKILL.md`.

## Roles

A pull request adds no new role. It uses the issue's initiator and handler.

| Role | In a pull request |
|---|---|
| Handler | Opens the pull request |
| Initiator | Reviews the pull request. The review is part of acceptance |

## Relation to issues

1. Every pull request relates to at least one issue.
2. A pull request may relate to several issues.
3. A pull request does not relate to two issues that are parent and sub-issue,
   or where one depends on the other. Indirect relations count too, such as a
   sub-issue of a sub-issue. Relate only the sub-issue side, or the side that is
   depended on.
4. An issue may have several pull requests. The number is not specified.
5. Related issues may be added or removed until the pull request is merged. At
   least one stays at all times.

Rule 3 prevents a circular wait: the parent can request acceptance only after
the sub-issue is closed, the sub-issue closes only after the pull request is
merged, and the pull request merges only when the parent is in Needs
acceptance. Dependencies behave the same way.

## Body

The body has these sections, under these exact headings.

| Heading | Required | Holds |
|---|---|---|
| Related issues | Yes | The numbers of all the issues this pull request relates to |
| Description | No | What changed, and why this way |
| Verification | No | How to check the result against the completion criteria |

Whether to use a closing keyword such as `Closes #123` when relating an issue is
decided case by case.

The template is `assets/pull_request_template.md`. It is a reference. A
repository that already has its own pull request template uses that.

## States

| State | Meaning |
|---|---|
| Draft | Opened, not ready for review yet |
| Ready for review | Ready to be reviewed |
| Merged | The changes are on the target branch |
| Closed | Abandoned without merging |

The initiator reviews only pull requests that are Ready for review, not drafts.

A pull request may be opened, and reopened, as either Draft or Ready for
review. Only a pull request that is Ready for review can be merged.

| From | To | Who | Action | Precondition |
|---|---|---|---|---|
| none | Draft or Ready for review | Handler | Open the pull request | It relates to at least one issue |
| Draft | Ready for review | Handler | Mark as ready | none |
| Ready for review | Draft | Handler | Convert back to draft | none |
| Ready for review | Merged | Anyone | Merge | All related issues are in Needs acceptance, and the initiator has accepted the current content of this pull request; if the project has automated checks configured, they all pass |
| Draft, Ready for review | Closed | Anyone | Close | none |
| Closed | Draft or Ready for review | Anyone | Reopen | none |

Who merges, who closes a pull request that is no longer needed, and who reopens
one is not specified.

The history of the target branch must stay linear. The merge method is not
restricted any further.

## On GitHub

| Convention | GitHub |
|---|---|
| Related issues | The issues listed in the body's Related issues section. A link in the sidebar does not replace it |
| Draft | An open pull request that is a draft |
| Ready for review | An open pull request that is not a draft |
| Merged | A merged pull request |
| Closed | A pull request that is closed and not merged |

A check request opened by the merge queue is also a GitHub pull request, but it
is not a pull request in the sense of this file, and the table above does not
apply to it. See `merge-queue.md`.

Keeping the history linear on GitHub means merging without a merge commit:
either a squash merge or a rebase merge.

With a squash merge the pull request becomes one commit whose header is the
title. Write the title as a commit header, and the squash commit's message, in
the repository's commit convention (the `commit-convention` skill).
