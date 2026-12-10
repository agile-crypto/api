# Configured checks and observed limits

Commands are from the cited config/README unless identified as confirmed local checks.
Use their normal module directory for development. For read-only checks, do not run
generation, tidy, full build/test fixtures, dependency installation or graph refresh in source trees.
Place caches/temp outputs outside the source trees. Full CI gate outcomes remain unconfirmed.

## CI and publication matrix

| Repo / job | Exact configured gate | Evidence | What it does not prove |
|---|---|---|---|
| api / Publish citius-api-go `publish` | In api/proto: `buf lint`, `buf generate`; assembled module: `go mod tidy`, `go build ./...` | `api/.github/workflows/publish-citius-api-go.yml:39`; `api/.github/workflows/publish-citius-api-go.yml:43`; `api/.github/workflows/publish-citius-api-go.yml:108` | No PR trigger, breaking check, Go source/output drift test or consumer test |
| api / Publish citius-api-python `publish` | `buf lint`; `buf generate --template buf.gen.python.yaml`; package/build/import wheel; `pip check` | `api/.github/workflows/publish-citius-api-python.yml:41`; `api/.github/workflows/publish-citius-api-python.yml:45`; `api/.github/workflows/publish-citius-api-python.yml:83`; `api/.github/workflows/publish-citius-api-python.yml:97` | No breaking/catalog/SDK parity gate; generated destination is outside this workspace |
| server / Publish citius-provider-go `publish` | `buf lint --path server/provider`; `buf generate --path server/provider`; assembled tidy/build | `citius-server/.github/workflows/publish-citius-provider-go.yml:43`; `citius-server/.github/workflows/publish-citius-provider-go.yml:47`; `citius-server/.github/workflows/publish-citius-provider-go.yml:96` | provider-v*/dispatch only; no breaking or recorded generated-tree parity |
| core / CI `ci` | `make ci BASE=origin/${{ github.base_ref || 'main' }}` → lint-go, lint-proto, lint-diff, race tests | `citius-core/.github/workflows/ci.yml:43`; `citius-core/Makefile:51` | No buf breaking; negative tests do not prove every implementation path |
| server / CI `ci` | `make proto`, then `make ci BASE=origin/${{ github.base_ref || 'main' }}` → lint, race, smoke | `citius-server/.github/workflows/ci.yml:60`; `citius-server/.github/workflows/ci.yml:74`; `citius-server/Makefile:83` | Generation is staging, not provider-go drift comparison; no special build tags |
| generated Go repos | No tracked CI, tests, Makefile or local lint configuration found | Upstream build gate: `api/.github/workflows/publish-citius-api-go.yml:109`; `citius-server/.github/workflows/publish-citius-provider-go.yml:97` | A compiling unreleased sibling replacement is not independent release validation |
| Go SDK | No tracked workflow/lint config found; Makefile `make ci` invokes `golangci-lint run ./client/...` and `go test ./client/... -race -count=1` | `citius-go-sdk/Makefile:50`; `citius-go-sdk/Makefile:34`; `citius-go-sdk/Makefile:62` | No verified usable lint policy; embedded module excluded; target existence is not a green gate |
| Python SDK / CI `test` | Install `.[test]`, `ruff check .`, `pytest`, `python -m build`; Python 3.10/3.12 matrix | `citius-python-sdk/.github/workflows/ci.yml:16`; `citius-python-sdk/.github/workflows/ci.yml:23`; `citius-python-sdk/.github/workflows/ci.yml:24`; `citius-python-sdk/.github/workflows/ci.yml:25`; `citius-python-sdk/.github/workflows/ci.yml:26` | No mypy or live-server all-RPC conformance gate |
| UI / CI `quality` | `uv sync --extra dev --locked`; format-check, Ruff, mypy, pytest, uv build and gitleaks | `citius-ui/.github/workflows/ci.yml:20`; `citius-ui/.github/workflows/ci.yml:21`; `citius-ui/.github/workflows/ci.yml:22`; `citius-ui/.github/workflows/ci.yml:23`; `citius-ui/.github/workflows/ci.yml:24`; `citius-ui/.github/workflows/ci.yml:26` | Sibling SDK source must exist; mypy has selected files/import exemptions |
| C library / CTest, no tracked CI found | README `cmake -S . -B build`; `cmake --build build`; `ctest --test-dir build --output-on-failure` | `citius-c-api/README.md:37`; `citius-c-api/README.md:38`; `citius-c-api/README.md:39` | Default stub crypto, snapshot-only conformance; Python/ABI checks conditional |
| citius-plans | Local plancheck, not a tracked CI job | `citius-plans/PLAN_FORMAT.md:117`; `engineering-practice/plan/plancheck.py:112` | Recorded Go/flow consistency, not universal wire/Python/C ABI analysis |

Public workflows trigger main/v* push or dispatch, not pull requests:
`api/.github/workflows/publish-citius-api-go.yml:11`; `api/.github/workflows/publish-citius-api-python.yml:8`.
Provider publication triggers provider-v* tags or dispatch:
`citius-server/.github/workflows/publish-citius-provider-go.yml:15`.
No repository branch-protection settings or remote job results were inspected.

## Buf configuration and confirmed local checks

| Directory | Configuration | Confirmed non-generating command |
|---|---|---|
| `api/proto` | FILE breaking; BASIC lint; IMPORT_USED, PACKAGE_DIRECTORY_MATCH, PACKAGE_SAME_DIRECTORY, PACKAGE_SAME_GO_PACKAGE exceptions | `buf lint`; `buf build`; `buf breaking --against '../.git#ref=main,subdir=proto'` |
| `citius-server/proto` | Same FILE/BASIC and four exceptions; public copies and provider/storage sources share this build | `buf lint`; `buf build`; `buf lint --path server/provider`; `buf build --path server/provider`; `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` |
| `citius-core/proto` | FILE/BASIC; IMPORT_USED and PACKAGE_DIRECTORY_MATCH exceptions | `buf lint`; `buf build`; `buf breaking --against '../.git#ref=main,subdir=proto' --path store` |

Evidence: `api/proto/buf.yaml:5`; `api/proto/buf.yaml:10`; `api/proto/buf.yaml:13`;
`citius-server/proto/buf.yaml:5`; `citius-server/proto/buf.yaml:10`; `citius-server/proto/buf.yaml:13`;
`citius-core/proto/buf.yaml:4`; `citius-core/proto/buf.yaml:9`; `citius-core/proto/buf.yaml:14`.
Server Makefile's header claims buf breaking, but its lint-proto recipe runs only lint:
`citius-server/Makefile:14`; `citius-server/Makefile:182`.
Do not silently replace a supported release baseline with HEAD/self-comparison.

## GOLDEN_RULES §7: actual mechanical boundaries

| §7 check / golden rule | Actual config or script | Limit |
|---|---|---|
| 1 / R1.5 | Server depguard `grpc-handlers-thin`: `citius-server/.golangci.yml:37` | Non-test handlers; provider port message imports allowed; caching not checked |
| 2 / R1.1, R2.4 | Core depguard `core-no-adapters`: `citius-core/.golangci.yml:125` | Non-test code; includes grpc/status; not a runtime policy fence |
| 3 / R2.4 | Server type-aware forbidigo status.Error/Errorf/New/Newf: `citius-server/.golangci.yml:83`; mapper exception `citius-server/.golangci.yml:124` | Other excluded paths/tests/generated files and unbuilt tags are not universal coverage |
| 4 / R2.8 | Forbidigo panic and exit/fatal plus revive deep-exit: `citius-core/.golangci.yml:162`; `citius-server/.golangci.yml:86` | Shipping contract stubs fail default gate; optional tags require their own lint/test |
| 5 / R6.1 | Added production Go comment IDs: `citius-core/scripts/golden_rules_diff.py:23`; hook `citius-core/.githooks/pre-commit:12` | Diff-only; unresolvable base skips at `citius-core/scripts/golden_rules_diff.py:73` |
| 6 / R4.5 | Removed/rewritten assertions warn: `citius-core/scripts/golden_rules_diff.py:91` | Exit depends on comment findings, not warnings: `citius-core/scripts/golden_rules_diff.py:99`; no YAML weakening fence |

The two CI workflows pin golangci-lint v2.14.0:
`citius-core/.github/workflows/ci.yml:37`; `citius-server/.github/workflows/ci.yml:68`.
Both configs enable cyclop, depguard, errcheck, errorlint, exhaustive, forbidigo, gocognit,
gosec, govet, ineffassign, misspell, nilerr, revive, staticcheck and unused.
Evidence: `citius-core/.golangci.yml:6`; `citius-server/.golangci.yml:6`.
Configured formatters are gofmt/goimports; a formatter list is not proof CI runs formatting.
Ruff SDK selects E/F/I/UP/B/ASYNC; UI E/F/I. UI mypy is strict for selected files with
citius_api/citius_sdk/grpc/protobuf import exemptions.
Evidence: `citius-python-sdk/pyproject.toml:38`; `citius-ui/pyproject.toml:52`;
`citius-ui/pyproject.toml:56`; `citius-ui/pyproject.toml:57`; `citius-ui/pyproject.toml:83`.
Core/server hooks are present, but installation must be checked per clone. `_hooks-check`
only warns; it does not require installation. Pre-push runs make ci; pre-commit runs diff checks.
Evidence: `citius-core/Makefile:54`; `citius-server/Makefile:86`;
`citius-server/.githooks/pre-commit:12`; `citius-server/.githooks/pre-push:14`.
The hook text suggests bypassing; R6.6 forbids agents doing so. Human approval/staging is review-only.

## Conformance and actual review results

| Check | Result | Interpretation |
|---|---|---|
| Buf 1.73.0 lint/build, all three source trees | pass | Schema compiles/lints with current exceptions |
| Public FILE breaking against local main | fail, exit 100, six diagnostics | Four field deletions and two generated map-entry message deletions |
| Provider FILE breaking against local main | pass | Current source vs main only; does not match provider-go snapshot |
| Core storage FILE breaking against local main | fail, exit 100, one diagnostic | KeyVersion.extractable=15 deleted despite reservation |
| C tier1_vocabulary | pass | 41 enums + CryptoErrorCode, 286 values, pinned snapshot only |
| C tier1c_oneof_tags | pass | 27 registered tags across six oneofs, not every union |
| C tier1b_surface | pass | Exactly 90 pinned RPCs in seven services |
| C tier1c_fields | pass | Heuristic checks 1006 fields across 245 messages; stated exemptions/blind spots |
| C descriptor SHA256 | matches provenance | 36480188a689a306992477334e6494efd7242b390efdab70a2c6156d9b309133 |

The C scripts were run with `python -B` in a temporary environment, not by rebuilding the source.
CTest registers Python conformance only under Python3_FOUND: `citius-c-api/tests/CMakeLists.txt:49`.
ABI exits 0 without abidw or a baseline: `citius-c-api/conformance/tier4_abi_baseline.sh:31`;
`citius-c-api/conformance/tier4_abi_baseline.sh:49`. No abi-baseline.xml was present.
Status mapper tests, full Go/Python/UI CI, C binaries/ABI diff, publication/regeneration,
live-server/HSM/FIPS and independent crypto interop were not run. Their outcomes are unconfirmed.