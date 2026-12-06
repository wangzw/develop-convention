# Plan: search: rebuild the index on schema change (#311)

Task: search schema versioning (#300). Units: storage: versioned schema records (#240),
e2e: multi-node cluster harness (#217), search: drop the legacy tokenizer (#312), and this one.

## Goal and scope

When a stored schema record changes version, the search service rebuilds the affected
index in the background instead of failing queries. Design: docs/design/search-index.md,
section "Schema changes".

## Dependencies and where it merges

- storage: versioned schema records (#240). This unit and #240 are grouped on the
  integration branch `integration/search-schema`, cut from the latest origin/main.
  Where it starts: once #240 has merged into `integration/search-schema`, cut from that
  branch; nothing in this unit can be written against an interface alone, since the
  rebuild reads the version records #240 lays out. When it lands: with the integration
  branch.
- e2e: multi-node cluster harness (#217). Where it starts: the work item "end-to-end
  rebuild test" starts once #217 has landed on main, rebasing the integration branch
  onto it; the other work items do not wait for #217.
- search: drop the legacy tokenizer (#312). It touches the same query path, and the user
  has ruled that #312 lands before this unit. It is not a start condition: start without
  waiting for it and rebase at merge.

## Work items

- version watcher: subscribe to schema record changes and queue a rebuild.
- background rebuild: rebuild the affected index without blocking queries.
- end-to-end rebuild test: change a schema version on a three-node cluster and check
  that queries keep answering during the rebuild.

## Gate

Targeted tests for each work item; the full gate and the end-to-end tests run on the
integration branch once the group is complete.

## Merge requirements

Merge into `integration/search-schema`; the integration branch lands on main through the
merge train, pushing as authorized.
