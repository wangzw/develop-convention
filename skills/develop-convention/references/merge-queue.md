# Merge queue

Contents: scope, purpose, relation to pull requests and issues, terms, branches,
check requests, entering the queue, resources, boarding, checking, failures that
do not count, landing, failure, broken target branch, changes midway, after
ejection or drop.

## Scope

A repository that can use the hosting platform's merge queue uses it, following
the platform's algorithm and way of working. A repository that cannot uses the
algorithm in this file. The rest of this file is about that second case, train
mode.

This file defines the algorithm and the branches it uses. It does not say which
tool implements it.

## Purpose

The target branch must keep a linear history. When several work branches wait to
land, each one that lands forces the ones behind it to rebase and rerun the
automated checks, which wastes compute and time. The merge queue checks waiting
work branches in batches and lands them in batches, so that fewer check runs are
needed and everything lands sooner.

The merge queue has one objective: to land work branches that are ready on
the target branch as soon as possible. Fewer runs serve it. The measure is the time from entering the queue to
landing, and from acceptance to entering the queue. A decision that lengthens
either for a reason this file does not give is wrong.

## Relation to pull requests and issues

The pull request rules in `pr.md` are used only when the repository uses the
platform's merge queue. With this algorithm:

1. No pull request is opened per work branch. The initiator reviews by comparing
   the work branch with the target branch.
2. When requesting acceptance, the handler states which target branch the work
   branch is meant for. How is not specified.
3. The merge queue cares only about merging, not about issues. An issue that can
   be closed automatically is closed automatically; otherwise it is closed by
   hand. With no pull request, only a closing keyword in a landed commit
   message closes an issue automatically, and commit messages carry closing
   keywords only where the project's commit convention asks for them.

To trigger the automated checks the queue may use a pull request on the hosting
platform, called a check request. A check request is not a pull request in the
sense of `pr.md`. See "Check requests".

## Terms

Each target branch has its own merge queue, with its own waiting branches and
its own train.

| Term | Meaning |
|---|---|
| Run | One pass of the checks the project sets for a run; where it sets none, of all its automated checks |
| Waiting work branch | A work branch that has been put in the merge queue and is not on the train at the moment |
| Train | The work branches stacked in order on the target branch that are being checked or bisected and have not landed yet |
| Segment | A group of work branches that boarded together, or a part split off from a failed segment during bisection. Each segment has one train branch and gets one run |
| Check request | A pull request opened on the hosting platform in order to run the automated checks on a train branch. It is not a pull request in the sense of `pr.md` |
| Train capacity | The most work branches the train may hold at once, counted across all segments. It is 8 unless the project sets another number |
| Resources | What runs take while they go on, which limits how many runs can go on at once. See "Resources" |
| Demand | The most resources one run holds at once. See "Resources" |
| Void | A segment is given up: its run is stopped, its train branch deleted, its check request ended, and its work branches return to waiting |
| Return to waiting | A work branch leaves the train and is a waiting work branch again. Nobody has to put it back |
| Eject | A work branch is identified as the one that caused a failure and leaves the merge queue |
| Drop | A work branch no longer meets the condition for entering the queue, or conflicts with the target branch, and leaves the merge queue |

An example with three segments:

```
target <- [A B C] <- [D] <- [E F]        waiting: G H
```

The letters are work branches. Each segment's run covers everything from the
target branch to the end of that segment.

Where this file leaves a value to the project, such as the checks of a run, the
train capacity, the CPU oversubscription ratio, the time limit of a run or the
demand of a run, the project states it in its own documentation, where whoever
runs the merge queue reads it.

## Branches

| Branch | Purpose | Name | Lifetime |
|---|---|---|---|
| Target branch | Where changes land | Chosen by the project | Long-lived |
| Work branch | The changes of one piece of work | See "Work branches" in `SKILL.md` | Until it lands or is abandoned |
| Train branch | One segment of the train; the automated checks run against it | `train/<target branch>/<time>` | Until the segment lands, fails or is voided |

1. Each segment has one train branch. The time in the name is when the segment
   is built, as date plus time of day in UTC, for example
   `train/main/20261126-153045`. A further segment built in the same second gets
   a sequence number, for example `train/main/20261126-153045-2`.
2. A train branch starts from the end of the previous segment's train branch;
   the first segment starts from the end of the target branch. The segment's
   work branches are then stacked on it in order.
3. When a work branch is stacked on the train, keep its original commits where
   possible; where they cannot be kept, squash them into one commit. The project
   decides what counts as "cannot be kept". The squashed commit's message
   follows the repository's commit convention.
4. Only the merge queue writes to train branches. A train branch is deleted once
   its segment has landed, failed or been voided.

## Check requests

How the automated checks are triggered on a train branch is not specified. One
way is to open a pull request for the train branch on the hosting platform. That
pull request is called a check request.

On the platform a check request and a pull request are the same kind of object,
but they are different things. A pull request is the unit of review defined in
`pr.md`. A check request is only a means of triggering the automated checks, and
none of the rules in `pr.md` apply to it.

| | Pull request | Check request |
|---|---|---|
| Purpose | Review the changes of one piece of work | Trigger the automated checks on a train branch |
| Opened by | The handler | The merge queue |
| Source branch | A work branch | A train branch |
| Review | The initiator reviews it; the review is part of acceptance | Nobody reviews it |
| Relation to issues | Must relate to at least one issue | Need not relate to any issue |
| States | Draft, Ready for review, Merged, Closed | Not applicable; it is opened and ended with its segment |
| Acceptance and delivery | Acceptance must pass before merging | Plays no part in judging acceptance or delivery |

Recognize and handle a check request like this:

1. Its source branch is a train branch, and its title is the train branch's
   name.
2. It is opened when the segment is built and ended when the segment lands,
   fails or is voided. Whether the platform shows it as merged or closed has no
   meaning in the convention.

## Entering the queue

Entering the queue is an action: someone puts the work branch at the tail of
the merge queue of the target branch it is meant for. Who does this is not
specified.

The condition for putting it there is that the initiator has accepted the
current content of this work branch. Whoever puts it in the queue is responsible
for the condition being met; the merge queue does not check it.

A work branch is put in the queue as soon as the condition is met. It is not
held back for anything else, such as an order someone would like the work to
land in or the state of the train.

## Resources

Resources limit how many runs can go on at once. That decides how many trains
are checked at once, where the merge queues of several target branches or
repositories draw on the same resources, and how many segments of each train
are checked at once.

How resources are counted depends on where the checks run:

1. On a hosting platform, resources are counted in runners. Runners of
   different types, such as different operating systems, architectures or
   machine sizes, are counted separately and never stand in for one another.
2. Without a platform, where the checks run on the project's own machines,
   resources are counted in CPU and memory, per machine. CPU may be
   oversubscribed: the runs on a machine may together need more CPU than it
   has, up to a ratio the project sets. Memory may not: the runs on a machine
   together never need more memory than it has available.

The demand of a run is the most it holds at once: on a platform, the most jobs
it runs at once on runners of each type; without a platform, its peak CPU and
memory. The project records the demand from measured runs. A rerun of one job
or one test demands only what that job or test takes.

The available resources are what the merge queue can use at the moment it
judges: on a platform, the idle runners of each type; without a platform, each
machine's CPU times the oversubscription ratio, and its memory, less what the
runs already going and other work on the machine hold. A run holds its
resources from when it starts until it ends or is stopped; voiding a segment
stops its run and frees them.

A run fits when the available resources cover its demand: on a platform, for
every runner type it uses; without a platform, for both CPU and memory on one
machine. A run that does not fit is not started, because:

1. On a platform, the jobs that find no idle runner queue for one. The run does
   not fail, but it holds its place on the train without making progress, and
   the segments behind it wait on it.
2. Without a platform, the run fails or makes other runs fail: processes are
   killed for lack of memory, and tests slow down past their time limits. Such
   a failure is an infrastructure failure (see "Failures that do not count")
   and costs a rerun.

The goal of scheduling is to use the resources as fully as possible without
exceeding them and without leaving work waiting: no run is started that does
not fit, and while a waiting work branch or a bisection part could start a run
that fits, the resources are not left idle. Whenever a run ends or is stopped,
judge at once whether the freed resources fit another run.

## Boarding

Waiting work branches board when both conditions hold:

1. Another run fits in the available resources (see "Resources").
2. The train is not full.

On boarding, the waiting work branches are attached in order to the tail of the
train as one segment, and a run starts at once. A segment holds no more work
branches than the train has free places.

When the conditions do not hold, the work branches wait. Those waiting
accumulate and board together once the conditions hold. When the train is full,
waiting work branches can board as soon as a segment at the front lands and
frees places; they do not wait for the whole train to finish.

Whether another run fits is judged as "Resources" says, from the demand the
project recorded and the resources available at that moment, never from a fixed
number of runs.

So when resources are plentiful, they are traded for time and a single work
branch may form a segment as soon as it arrives. When resources are tight, the
queue falls back to waiting and batching. Train capacity is the last limit.

Boarding does not wait for the segments already on the train: as soon as both
conditions hold, waiting work branches board as a new segment behind them,
before their runs end and before they land. Besides the two conditions, only
these rules keep a waiting work branch from boarding now: a conflict when
boarding (below), a failed segment whose bisection has not ended (see
"Failure"), and a
broken target branch (see "Broken target branch"). Nothing else does: not an
order of landing that is not a dependency between the work branches, not
spacing boardings to avoid conflicts or intermittent failures, not a fixed
number of segments or runs set in place of the judgement above.

Waiting work branches are served first come, first served. The merge queue does
not tell urgent work from other work. The only change that skips the queue is
the fix for a broken target branch (see "Broken target branch").

A work branch that conflicts when boarding does not board; the others board as
usual. If it conflicts with the target branch itself, drop it. If it conflicts
only with content on the train that has not landed yet, leave it waiting and
judge again once that content has landed or left the train. Stacking work
branches again, after a void or a bisection, is boarding too: a conflict there
is never resolved on the train either.

## Checking

Each segment gets one run, on the content at its end. The other commits inside
the segment are not checked separately.

A run that times out counts as a failure, unless the timeout is an
infrastructure failure (see "Failures that do not count"). The project sets the
time limit. Time a run spends queued for a runner does not count toward it.

Content that has already passed is not run again. When a segment's content is
identical to content that already passed the automated checks, skip the run and
treat it as passed. For example: there is no other segment on the train, a
single work branch boards, and it already sits on the latest commit of the
target branch and has passed the checks there. Content identical to content that
failed is run again as usual.

A handler may run the automated checks on its own work branch at will. This is
not required.

## Failures that do not count

A run does not pass when any check fails, except for the three kinds of failure
below, which are not the segment's failure. A failure that fits none of them,
or where it is unclear whether it fits, is the segment's failure.

A test that fails intermittently is fixed afterwards, not by holding back the
segments that happen to meet it: it does not block landing, but its issue must
be fixed.

1. **Infrastructure failure.** The check gave no verdict on the content: the
   runner went away or restarted, the job was cancelled or timed out because of
   the machine rather than the content, a process was killed for lack of memory
   because runs were started that did not fit (see "Resources"), a tool or
   dependency could not be downloaded or verified. Rerun only the affected job on the same content; the
   segment keeps its place and nothing is bisected or ejected. Report the cause
   to whoever maintains the checks. While the infrastructure stays down, the
   segment waits for it.
2. **Known intermittent test.** The failing test has an open issue recording
   that it fails intermittently, and the segment changes neither the test nor
   the code it exercises. The failure does not count; nothing is rerun. Add the
   run and the failure output to that issue.
3. **New intermittent failure.** The failing test has no such issue, and the
   segment changes neither the test nor the code it exercises. Rerun only that
   test, once, on the same content (where the checks cannot run one test alone,
   the job containing it; never the whole run). If it fails
   again, it is the segment's failure. If it passes, open a Bug issue recording
   the test as failing intermittently, with the failed run's output, before the
   segment lands; from then on it is a known intermittent test. The project
   decides who confirms that the segment does not touch the test.

A failure in a test the segment does change, or in the code it exercises, is
the segment's failure however intermittent it looks, since the segment may have
introduced it; bisection settles it (see "Failure").

The same three kinds apply to the checks on the target branch itself, with
the difference "Broken target branch" gives.

## Landing

Segments land in order. When a segment has passed its run and every segment in
front of it has landed, the target branch is fast-forwarded to the end of the
segment's train branch, and the segment's work branches land with it as a whole.
What lands is exactly the content that was checked.

## Failure

The principle for handling a failure: land what can land as soon as possible;
the rest returns to waiting and is formed into segments again.

When a segment's run does not pass:

1. The segments behind it are voided at once. The segments in front of it are
   unaffected and land as usual when they pass.
2. The segment waits for the segments in front of it. If any of them does not
   pass, this segment is voided too. If all of them pass, bisect within this
   segment.

Bisection finds the first work branch that causes the failure. Check the first
half of the segment as a new segment: if it passes, the problem is in the second
half; if it does not, the problem is in the first half. Narrow down this way to
a single work branch. When the number of work branches is odd, the first half
takes the extra one. Every part checked during bisection is treated as an
ordinary segment with its own train branch: the first part starts from where the
failed segment started, and each later part starts from the end of the part
before it; when a part does not pass, the parts behind it are voided. When the
available resources fit the runs of several parts, those parts are checked at
once rather than one after another.

The part whose content would equal the failed segment's is not run again. Once
everything in front of the last remaining work branch has passed, that work
branch is the one identified, with one exception. When the failure has not
reproduced since the original run (no run during the bisection failed a test
that failed in it, and no rerun of that test failed), rerun only the failing
test, once, on the failed segment's content. If it fails, that work branch is
identified. If it passes, the original failure was intermittent: open a Bug
issue recording the test as failing intermittently, naming the segment's work
branches that change it or the code it exercises, with the original run's
output; the segment has then passed, and its work branches land.

When bisection ends:

1. Eject the work branch it identified.
2. The work branches in front of it in the segment land on the target branch.
3. The work branches behind it in the segment return to waiting.

From the moment a segment does not pass until bisection ends or stops, waiting
work branches do not board.

Work branches that return to waiting are ordered by when they originally entered
the queue, ahead of those that entered later.

## Broken target branch

A failure in the checks on the target branch itself is acted on as soon as it
is seen. It is judged by the three kinds in "Failures that do not count", and
only a failure that counts means the target branch is broken. A new
intermittent failure is never let go because its rerun passed: whatever the
rerun shows, open a Bug issue recording the test as failing intermittently,
with the failed run's output, and the issue is fixed like any other. The rerun
decides only whether the target branch is broken: if the test fails again, it
is.

While the target branch is broken:

1. No new segment is formed; waiting work branches keep waiting.
2. Segments already being checked finish. One that passes lands as usual. One
   that does not pass is voided and its work branches return to waiting;
   nothing is bisected or ejected, since its failure cannot be told apart from
   the target branch's own.
3. The target branch is fixed forward: the fix is a truly urgent change (see
   "Changes midway"), checked on its own and landed directly on the target
   branch. A Bug issue records the failure, and the fix carries a test that
   reproduces it.
4. Reverting the change that broke the target branch is the exception. It is
   taken only for a stated reason why a forward fix cannot be made quickly,
   such as a defect in the design, and the reason is recorded with the
   decision. The revert is a new commit on the target branch, landed like a
   fix; the work branches it reverts go back to their handlers.
5. Once the fix or the revert has landed and the checks on the target branch
   pass, segments are formed again.

## Changes midway

A work branch that is waiting or on the train must be dropped when it gets new
commits, or when it no longer meets the condition for entering the queue.

When a work branch on the train is dropped, its segment and the segments behind
it are voided, and the other work branches return to waiting to be formed into
segments again. When a work branch is dropped during bisection, bisection stops
and the other work branches of the segment being bisected return to waiting.

When the target branch is changed directly, bypassing the merge queue, the whole
train is voided and all its work branches return to waiting to be formed into
segments again. A truly urgent change, which is only the fix for a broken target
branch, is handled exactly this way: it does not
board the train; it is checked on its own and landed directly on the target
branch.

## After ejection or drop

A work branch that was ejected or dropped does not return to waiting by itself.
It has to be put in the queue again, under the same condition, at the tail.

For a work branch ejected because of a failed run, the earlier acceptance still
stands as long as its content has not changed, so it can be put in the queue
again directly.
