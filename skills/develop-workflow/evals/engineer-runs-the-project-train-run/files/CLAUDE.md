# lantern

lantern is a small file-watching agent for Linux and macOS, written in Go.

## Checks

- `make lint`: gofmt, go vet and staticcheck.
- `make test-short`: the unit tests, without the slow ones.
- `make test-race`: all unit tests under the race detector.
- `make e2e-smoke`: the end-to-end smoke tests, a few minutes.
- `make e2e`: the full end-to-end suite, about an hour.
- `make check`: the full gate, all of the above.

## Merge Train

A train run runs, in this order:

1. `make lint`
2. `make test-short`
3. `make e2e-smoke`
