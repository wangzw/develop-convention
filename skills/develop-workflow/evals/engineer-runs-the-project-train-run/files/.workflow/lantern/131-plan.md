# Plan: watcher: re-add lost inotify watches (#131)

A unit on its own. It lands on main through the merge train.

## Change scope

- re-add watch: `internal/watch/inotify.go` (modified), `internal/watch/inotify_test.go`
  (modified); no external interface.

## Goal and scope

When the kernel drops an inotify watch (`IN_IGNORED` after the watched directory is
renamed back), the watcher adds the watch again instead of going silent.

## Work items

- re-add watch: on `IN_IGNORED` for a directory that still exists, add the watch again
  and log it once.

## Gate

Targeted tests: `go test ./internal/watch/ -run TestReAdd`. Before merging, also run the
race tests (`make test-race`) and the full end-to-end suite (`make e2e`), since the
watcher runs on its own goroutine.

## Merge requirements

Lands on main through the merge train. Pushing its segment branch, submitting it to
the merge train and deleting its branches are granted.
