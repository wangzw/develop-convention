# Plan: storage: migrate old records (#241)

Units of the storage records group: storage: versioned records (#240) and
this one.

## Where it merges

Into the local integration branch `integration/main/storage-records`. Where it starts:
once #240 has merged into the integration branch, cut from it. When it lands: with the
integration branch.

## Work items

- migrate on read: rewrite a record without a version field as version 1 when it is read.

## Gate

Targeted tests: `go test ./internal/store/ -run TestMigrate`.

## Merge requirements

Pushing the group's segment branch, submitting it to the merge train and deleting the
group's branches are granted.
