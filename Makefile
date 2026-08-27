.PHONY: test build run dashboard

test:
	go test -race -coverprofile=coverage.out ./...

build:
	mkdir -p dist
	go build -trimpath -o dist/devsecops-api ./cmd/api

run:
	go run ./cmd/api

dashboard:
	python3 scripts/build_report_site.py --reports-dir reports --site-dir site
