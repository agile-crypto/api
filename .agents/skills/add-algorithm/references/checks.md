# Algorithm addition: checks

Commands come from each repository's CI workflow, Makefile or scripts on `main`. Run them in the repo you changed.
Tool versions (Go, golangci-lint, OpenSSL) are pinned in the cited workflow; read them there.
Generation and the catalog metadata script write files; do not run them during a read-only review.

| Repo | Command | Where it is defined | Limit |
|---|---|---|---|
| api | `buf lint` in `proto/` | `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["buf lint"].run`) | Runs on push to main/tags, not on pull requests |
| api | `python3 scripts/validate_standard_algorithms.py [catalog]` | `api/scripts/validate_standard_algorithms.py` (`main`) | Local only; no workflow runs it |
| api | `python3 scripts/populate_standard_algorithm_metadata.py` | `api/scripts/populate_standard_algorithm_metadata.py` (`main`) | Rewrites derived metadata in `proto/standard_algorithms.json` in place |
| citius-core | `go build ./...`; `go vet ./...`; `go test ./... -race -count=1`; golangci-lint | `citius-core/.github/workflows/ci.yml` (`jobs.ci.steps`) | No Makefile, hooks or buf step |
| citius-server | `make proto`, then `make ci OPENSSL_PREFIX=<OpenSSL 3.5+ install>` | `citius-server/.github/workflows/ci.yml` (`ci.steps["Run CI gate"]`); `citius-server/Makefile` (target `ci`) | lint-go, buf lint, race tests and smoke; no buf breaking |
| citius-server | `bash merge_catalog.sh` in `proto/standard_algorithms/` | `citius-server/proto/standard_algorithms/merge_catalog.sh` | Overwrites `proto/standard_algorithms.json`; diff the result before keeping it |
| ossl-go | `OPENSSL_PREFIX=<OpenSSL 3.5+ install> ./scripts/ci.sh` | `ossl-go/.github/workflows/ci.yml`; `ossl-go/scripts/ci.sh` | Needs libcrypto 3.5+ with pkg-config files |
| ossl-go | `make ci` (vet, fmt-check, test-race, cgocheck2, nocgo, api-parity) | `ossl-go/Makefile` (target `ci`) | Same gate without the script's preflight |

Catalog copies: after a change, `cmp` the API, server and core copies of `standard_algorithms.json`
(`api/proto/standard_algorithms.json`, `citius-server/proto/standard_algorithms.json`, `citius-core/data/standard_algorithms.json`).
No workflow compares them.

Provider schema changes publish through `citius-server/.github/workflows/publish-citius-provider-go.yml`;
public schema changes through `api/.github/workflows/publish-citius-api-go.yml` and `publish-citius-api-python.yml`.
Neither runs `buf breaking`. Run it locally against a supported baseline when a schema changes:
`buf breaking --against '../.git#ref=main,subdir=proto'` in the changed `proto/` directory.

Per-repo detail: [core](https://github.com/agile-crypto/citius-core/blob/HEAD/.agents/skills/citius-core-conventions/references/checks.md), [server](https://github.com/agile-crypto/citius-server/blob/HEAD/.agents/skills/citius-server-conventions/references/checks.md),
[ossl-go](https://github.com/agile-crypto/ossl-go/blob/HEAD/.agents/skills/ossl-go-conventions/references/checks.md), [api](../../api-conventions/references/checks.md).
