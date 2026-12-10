.PHONY: lint test-short test-race e2e-smoke e2e check

lint:
	gofmt -l . && go vet ./... && staticcheck ./...

test-short:
	go test -short ./...

test-race:
	go test -race ./...

e2e-smoke:
	go test -tags e2e -run Smoke ./e2e/...

e2e:
	go test -tags e2e ./e2e/...

check: lint test-short test-race e2e
