# Issues

Contents: types, attributes, body, states, transitions, acceptance and delivery,
close reasons, relations between issues, on GitHub, without a hosting platform.

## Types

| Type | Definition |
|---|---|
| Bug | Actual behavior does not match the established expectation |
| Feature | Adds or changes externally visible behavior |
| Task | Work that does not change externally visible behavior, such as refactoring, dependency upgrades, or build configuration |

The type is an attribute of the issue, but it decides three other things:

1. What the body must contain.
2. An extra requirement for completion: a bug must have a test that reproduces it.
   The only exemption is a test that cannot be written: the handler states the
   reason explicitly, and the initiator confirms the exemption before the change
   lands.
3. Which close reasons are available.

All types share the same states and the same attributes. They differ only in
these three places.

## Attributes

All types share one set of attributes. When an attribute does not apply in the
current state, its value is NA.

1. NA is not the same as unfilled. Unfilled means it should be filled and is
   not yet; NA means it does not exist by definition. An optional attribute
   that has no value is normal and does not count as unfilled.
2. NA follows from the state. Nobody enters it. For example, the close reason is
   NA while the issue is not closed.

Two rules keep the attributes from growing:

1. Synonymous content is merged. A feature's acceptance criteria and a task's
   definition of done are both "completion criteria", and every type must state
   them.
2. Only information needed for filtering or statistics is an attribute. The
   rest goes in the body. Completion criteria are body content. A bug's affected
   version, steps to reproduce and environment are fixed body sections, not
   attributes.

There are seven attributes.

| Attribute | Filled by |
|---|---|
| Type | Initiator |
| Title | Initiator |
| Initiator | Recorded by the system |
| Handler | Handler |
| State | Changes with each transition |
| Close reason | Whoever closes the issue |
| Target version | Handler |

The target version is optional. The handler may change the type, title and
target version.

The handler is optional. If set, it is exactly one person, and it can be
replaced.

When each attribute must have a value is set by the preconditions and
postconditions of the transitions below.

## Body

| | Holds | Nature |
|---|---|---|
| Body | What this issue asks for | Always reflects the current requirement; editable |
| Comments | Questions, answers, the explanation given when closing | A record of the process; append only |

The body must contain these sections, under these exact headings. Anything else
is free-form.

| Section | Applies to |
|---|---|
| Completion criteria | All types |
| Affected version | Bug |
| Steps to reproduce | Bug |
| Environment | Bug |

For a bug, the completion criteria describe the expected behavior. The test that
reproduces the bug is required by the type and need not be listed.

When a bug is in unreleased code, the affected version is the affected commit
ID.

When an issue has an origin, put the origin issue's number in an "Origin"
section. This section is optional, and a sub-issue leaves it empty. See
"Relations between issues" for what origin means.

Both the initiator and the handler may edit the body, including the completion
criteria. A handler may, for example, translate the body into English. A change
of requirement must be written into the body. The body's final content is what
counts, and an edit does not have to be announced to the other side.

The issue templates are GitHub issue forms:

| Type | Template name | File |
|---|---|---|
| Bug | Bug report | `assets/issue-templates/1-bug.yml` |
| Feature | Feature request | `assets/issue-templates/2-feature.yml` |
| Task | Task | `assets/issue-templates/3-task.yml` |

These templates are a reference. A repository that already has its own issue
forms uses those.

## States

| State | Meaning | Who acts |
|---|---|---|
| Pending | Filed; the handler has not taken it up yet | Handler |
| Needs info | The handler asked for more information and waits for the initiator | Initiator |
| In progress | The handler has taken it up and is resolving it | Handler |
| Needs acceptance | The handler requested acceptance and waits for the initiator's review; once accepted, it waits for the handler to deliver | Initiator; after acceptance, the handler |
| Closed | Nobody has to act | Nobody |

Pending is the initial state. Once an issue leaves Pending it does not come
back, except by reopening or by a change of type.

A closed issue can be reopened. Reopening is the same as filing anew: the issue
goes to Pending.

Changing the type counts as reopening: the issue goes back to Pending and is
taken up again. Whatever the new type requires in the body is supplied by
whoever should supply it. To change the type of a closed issue, reopen it
first.

Reopening and changing the type leave the handler and the target version as
they are.

"Who acts" is not stored; it follows from the state. An initiator finds
everything waiting on them by looking at Needs info and Needs acceptance.

## Transitions

A transition may have a precondition and a postcondition. It cannot happen while
its precondition is unmet, and its postcondition is carried out with it.

Filing is the exception. An issue filed without the template may not meet the
precondition. It still goes to Pending, and the handler may ask for more
information.

| From | To | Who | Action | Precondition | Postcondition |
|---|---|---|---|---|---|
| none | Pending | Initiator | File the issue | Type and title are set; the body states the completion criteria; a bug's body also states the affected version, steps to reproduce and environment | The system records the initiator |
| Pending | In progress | Handler | Take it up | none | none |
| Pending | Needs info | Handler | Ask for more information | none | none |
| In progress | Needs info | Handler | Ask for more information | none | none |
| Needs info | In progress | Initiator | Supply the information | none | none |
| Needs info | In progress | Handler | Withdraw the request for information | none | none |
| Pending, Needs info, In progress, Needs acceptance | Closed | Handler | Reject | none | The close reason is Won't do or Duplicate; for a bug it may also be Cannot reproduce or Not a bug |
| In progress | Needs acceptance | Handler | Request acceptance | Its sub-issues and the issues it depends on are all closed | none |
| Needs acceptance | Closed | Anyone | Close after delivery | Delivered; its sub-issues and the issues it depends on are all closed | The close reason is Completed |
| Needs acceptance | In progress | Initiator | Acceptance fails; send back | none | none |
| Needs acceptance | In progress | Handler | Changes are needed; take back for rework | none | none |
| Pending, Needs info, In progress, Needs acceptance | Closed | Initiator | Withdraw | none | The close reason is Withdrawn |
| Closed | Pending | Initiator | Reopen | none | none |
| Needs info, In progress, Needs acceptance | Pending | Initiator or handler | Change the type | none | none |

In any of the four open states the initiator can withdraw and the handler can
reject.

## Acceptance and delivery

Acceptance means the initiator confirms the result. Only the initiator carries
it out and gives the verdict; the handler cannot. When there is a pull request,
reviewing it is part of acceptance. Each project decides the form of the
confirmation: it can be a comment or a formal approval. Where the project has
not decided, it is a comment.

Acceptance comes before merging. A pull request can be merged only after
acceptance has passed.

If the handler finds that more changes are needed after requesting acceptance,
it may take the issue back to In progress, and acceptance is done again
afterwards. If changes are needed after acceptance has passed and before
delivery, for example because of a conflict at merge time, the issue must go
back to In progress and be accepted again.

Delivery means the initiator has accepted the result; and where there are
changes, the accepted changes have also landed on the target branch.

After delivery, who closes the issue and how is not specified.

What acceptance looks at depends on how the repository merges. In platform mode
the initiator reviews a pull request, and only one that is ready for review; see
`pr.md`. In train mode the handler states the target branch when requesting
acceptance, and the initiator compares the work branch with it; see
`merge-queue.md`.

## Close reasons

The close reason is an attribute of the Closed state. It does not split Closed
into several states.

| Close reason | Closed by |
|---|---|
| Completed | Anyone, provided the issue is delivered |
| Won't do | Handler, by rejecting |
| Duplicate | Handler, by rejecting |
| Cannot reproduce | Handler, by rejecting |
| Not a bug | Handler, by rejecting |
| Withdrawn | Initiator, giving the request up |

Cannot reproduce and Not a bug apply only to bugs.

Not a bug covers two cases: the reported behavior matches the established
expectation; or the decision is not to fix it. A bug one decides not to fix is
not considered a bug. So a bug that will not be fixed is closed as Not a bug,
not as Won't do.

Won't do means the handler decides not to resolve the issue. That includes
being unwilling, finding it infeasible, and the initiator not responding. Which
one it is goes in the comment written when closing.

## Relations between issues

| Relation | Meaning | Constraint |
|---|---|---|
| Sub-issue | B is part of A; A is B's parent | B must be closed both when A requests acceptance and when A is closed after delivery |
| Dependency | A cannot be completed until B is; A depends on B | B must be closed both when A requests acceptance and when A is closed after delivery |
| Lineage | B was found while working on A; A is B's origin | none |

When working on A turns up something new, B, choose the relation this way:

1. B is a part that must be done to complete A: B is a sub-issue of A.
2. B is not part of A, but A cannot be completed until B is resolved: file B on
   its own, make A depend on B, and record A as B's origin.
3. B is not part of A and A does not have to wait for B: file B on its own and
   only record A as its origin.

When B is a change to another repository, file it in the repository that owns
that change, whichever repository A is in. The three relations hold as they
are, but a link across repositories (sub-issue, dependency, or an origin
written as `<owner>/<name>#<number>`) is made only where each side may show the
other: an issue in a public repository never names a private repository or
anything in it, such as its name, its issue numbers, hosts or addresses. Its
origin is then said in words, such as "found while deploying the service", and
the link is kept on the private side.

Sub-issues. A sub-issue has exactly one parent. The parent's state is not
derived from its sub-issues; parent and sub-issue each follow the transitions on
their own. When the parent is rejected or withdrawn, its sub-issues are not
affected and can complete their own life cycle.

Dependencies. A dependency does not change an issue's state. Dependencies must
not form a cycle.

Lineage. An issue has at most one origin. An issue that was not found while
working on another issue has no origin. A sub-issue does not fill in an origin;
the sub-issue relation already expresses its link to the parent. The origin is
written in the body.

## On GitHub

A read made right after a change may still return the state before it. When
what you read disagrees with what another party reported, read again before
treating it as a discrepancy.

Attributes:

| Convention | GitHub |
|---|---|
| Title, body, comments | The issue's title, body and comments |
| Initiator | The issue's author |
| Handler | The assignee, only one. To replace the handler, set the assignee again |
| Type | The issue type: Bug, Feature or Task |
| Target version | The milestone |

Setting the type. Where `gh issue create` and `gh issue edit` offer no option
for the issue type, set it through the REST API's `type` field, which takes the
type's name:

```
gh api repos/OWNER/REPO/issues -f title='...' -f type=Bug -F body=@body.md
gh api -X PATCH repos/OWNER/REPO/issues/NUMBER -f type=Bug
```

GitHub drops the type, labels, assignee and milestone silently when the caller
lacks the permission to set them. After setting any of them, read the issue back
and check that the value is there.

States. The state labels are `in-progress`, `needs-info` and
`needs-acceptance`. An issue carries at most one of them.

| State | On GitHub |
|---|---|
| Pending | Open, no state label |
| In progress | Open, labeled `in-progress` |
| Needs info | Open, labeled `needs-info` |
| Needs acceptance | Open, labeled `needs-acceptance` until acceptance passes; after that, no state label |
| Closed | Closed, no state label |

When acceptance passes, remove `needs-acceptance`. Remove any state label when
the issue is closed.

Close reasons. The close-reason labels are `cannot-reproduce`, `not-a-bug` and
`withdrawn`.

| Close reason | On GitHub |
|---|---|
| Completed | Closed as completed |
| Won't do | Closed as not planned |
| Duplicate | Closed as duplicate |
| Cannot reproduce | Closed as not planned, labeled `cannot-reproduce` |
| Not a bug | Closed as not planned, labeled `not-a-bug` |
| Withdrawn | Closed as not planned, labeled `withdrawn` |

Remove the close-reason label when the issue is reopened.

Relations:

| Relation | On GitHub |
|---|---|
| Sub-issue | A GitHub sub-issue |
| Dependency | A GitHub issue dependency, marked "blocked by" on the depending issue |
| Lineage | The origin issue's number in the body's Origin section |

Permissions. Labeling, setting the assignee or the milestone, and closing or
reopening someone else's issue need Triage permission or higher. When the
initiator lacks it, the label changes that are due are made by someone who has
the permission or by automation; how is not specified. The initiator might edit
the body or comment to tell the handler, labels might be tidied up periodically,
or a bot triggered by the close might do it. An initiator without the
permission cannot reopen the issue.

## Without a hosting platform

Where the project is not hosted on a platform, an issue is a file. Everything
above applies unchanged; only the representation differs.

1. One Markdown file per issue, named `<number>.md`, all in one directory the
   project chooses. Numbers start at 1, go up by one, and are never reused.
2. The file opens with the attributes, one per line: title, type, initiator,
   handler, state, close reason, target version, and the relations (parent,
   depends on).
3. The state line takes the place of the labels and of open and closed. It is
   one of `Pending`, `In progress`, `Needs info`, `Needs acceptance` and
   `Closed`.
4. The body follows, with the same sections and headings. Comments are appended
   under a `Comments` heading, each with its author and time.
5. There are no pull requests, and changes land through the merge train.
