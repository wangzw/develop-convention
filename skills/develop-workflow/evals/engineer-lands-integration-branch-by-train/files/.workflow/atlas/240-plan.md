# Plan: storage: versioned records (#240)

Local mode. Units of the storage records group: this one and storage: migrate old
records (#241).

## Where it merges

Into the local integration branch `integration/main/storage-records`, cut from the
latest main. The integration branch lands on main once the group is complete and has
been reviewed.

## Work items

- record version: write a version field in every stored record.

## Gate

Targeted tests: `go test ./internal/store/ -run TestVersion`.

## Merge requirements

Pushing main once the integration branch lands is granted.
