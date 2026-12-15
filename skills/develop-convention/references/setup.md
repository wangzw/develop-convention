# Setting up a repository

Setting a repository up means preparing what the convention relies on.

Platform settings, such as issue types, labels, the merge queue and branch
rules, are changed by whoever the user authorizes for it. Files such as the
issue forms are changes to the project and land like any other change.

## 1. Decide the merge queue mode

The repository must be hosted on GitHub; this convention does not cover a
repository with no hosting platform at all. Find out whether it can use the
hosting platform's merge queue. If it can, the mode is `platform`. If it
cannot, the mode is `train`.

## 2. Prepare what every repository needs

| Prepare | Stands for |
|---|---|
| Issue types Bug, Feature, Task | The three issue types |
| State labels `in-progress`, `needs-info`, `needs-acceptance` | The states In progress, Needs info, Needs acceptance |
| Close-reason labels `cannot-reproduce`, `not-a-bug`, `withdrawn` | The close reasons Cannot reproduce, Not a bug, Withdrawn |
| The three issue forms from `assets/issue-templates/`, copied to `.github/ISSUE_TEMPLATE/` | The body of each issue type |

The templates in `assets/` are a reference. If the repository already has issue
forms or a pull request template, keep and use its own, and do not overwrite
them.

## 3. Prepare what the mode needs

Platform mode:

| Prepare | Stands for |
|---|---|
| The platform's merge queue, enabled | Using it instead of the merge-train tool (`SKILL.md`, "Find out which merge queue the repository uses") |
| `assets/pull_request_template.md`, copied to `.github/` | The body of a pull request |
| The repository does not allow merge commits | The linear history of the target branch |

Train mode:

| Prepare | Stands for |
|---|---|
| The merge-train tool, installed and configured for this repository's target branches | Landing through the merge train |
