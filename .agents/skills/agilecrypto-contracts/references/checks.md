# Configured checks and observed limits

Commands are from the cited config/README unless identified as confirmed local checks.
Use their normal module directory for development. For read-only checks, do not run
generation, tidy, full build/test fixtures, dependency installation or graph refresh in source trees.
Place caches/temp outputs outside the source trees. Full CI gate outcomes remain unconfirmed.

## CI and publication matrix

| Repo / job | Exact configured gate | Evidence | What it does not prove |
|---|---|---|---|
| api / Publish citius-api-go `publish` | In api/proto: `buf lint`, `buf generate`; assembled module: `go mod tidy`, `go build ./...` | `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["buf lint"].run`, `publish.steps["buf generate"].run`, `publish.steps["go mod tidy and build"].run`) | No PR trigger, breaking check, Go source/output drift test or consumer test |
| api / Publish citius-api-python `publish` | `buf lint`; `buf generate --template buf.gen.python.yaml`; package/build/import wheel; `pip check` | `api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["buf lint"].run`, `publish.steps["Generate Python bindings"].run`, `publish.steps["Build and import generated wheel"].run`) | No breaking/catalog/SDK parity gate; generated destination is outside this workspace |
| server / Publish citius-provider-go `publish` | `buf lint --path server/provider`; `buf generate --path server/provider`; assembled tidy/build | `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["buf lint"].run`, `publish.steps["buf generate"].run`, `publish.steps["go mod tidy and build"].run`) | provider-v*/dispatch only; no breaking or recorded generated-tree parity |
| core / CI `ci` | `go build ./...`, `go vet ./...`, `go test ./... -race -count=1`, golangci-lint action (version pinned in the workflow) | `citius-core/.github/workflows/ci.yml` (`jobs.ci.steps`) | No buf lint or breaking; core has no Makefile or hooks; negative tests do not prove every implementation path |
| server / CI `ci` | Builds OpenSSL into `OPENSSL_PREFIX`, `make proto`, installs pinned golangci-lint, then `make ci` → `_hooks-check`, lint-go, buf lint, race tests, smoke | `citius-server/.github/workflows/ci.yml` (`ci.steps["Install golangci-lint"]`, `ci.steps["Run CI gate"]`); `citius-server/Makefile` (target `ci`) | Generation is staging, not provider-go drift comparison; no special build tags |
| generated Go repos | No tests or Makefile; citius-api-go has only a release-tagging workflow | `citius-api-go/.github/workflows/tag-generated-release.yml`; upstream build gates: `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["go mod tidy and build"].run`); `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["go mod tidy and build"].run`) | A compiling module is not independent release validation |
| Go SDK / MERGE-GATE `merge-gate` | Pinned golangci-lint, `golangci-lint run ./client/...`, `go test ./client/... -race -count=1` | `citius-go-sdk/.github/workflows/merge-gate.yml` (`merge-gate.steps["Lint client"]`, `merge-gate.steps["Run client tests"]`); `citius-go-sdk/.golangci.yml` | Client only; Makefile has no `ci` target; no live-server test |
| Python SDK / CI `test` | Install `.[test]`, `ruff check .`, `pytest`, `python -m build` over a Python matrix | `citius-python-sdk/.github/workflows/ci.yml` (`strategy.matrix.python-version`, `jobs.test.steps`) | No mypy or live-server all-RPC conformance gate |
| UI / CI `quality` | Checkout, init `citius-python-sdk` submodule, `uv sync --extra dev --locked`, format-check, Ruff, mypy, pytest, uv build | `citius-ui/.github/workflows/ci.yml` (`jobs.quality.steps`) | gitleaks step is commented out; mypy has selected files/import exemptions |
| C headers / CTest, no CI workflow | `cmake -S . -B build`; `cmake --build build`; `ctest --test-dir build --output-on-failure` | `citius-c-api/README.md` (§ Checking the headers) | Header-only: compiles headers and runs snapshot conformance; Python and ABI checks conditional |
| citius-plans | No tracked CI job or plan checker | `citius-plans/PLAN_FORMAT.md` | Contract and flow declarations are review-only |

Public workflows trigger main/v* push or dispatch, not pull requests:
`api/.github/workflows/publish-citius-api-go.yml` (`on.push`); `api/.github/workflows/publish-citius-api-python.yml` (`on.push`).
Provider publication triggers provider-v* tags or dispatch:
`citius-server/.github/workflows/publish-citius-provider-go.yml` (`on`).
No repository branch-protection settings or remote job results were inspected.

## Buf configuration and confirmed local checks

| Directory | Configuration | Confirmed non-generating command |
|---|---|---|
| `api/proto` | FILE breaking; BASIC lint; IMPORT_USED, PACKAGE_DIRECTORY_MATCH, PACKAGE_SAME_DIRECTORY, PACKAGE_SAME_GO_PACKAGE exceptions | `buf lint`; `buf build`; `buf breaking --against '../.git#ref=main,subdir=proto'` |
| `citius-server/proto` | Same FILE/BASIC and four exceptions; public copies and provider/storage sources share this build | `buf lint`; `buf build`; `buf lint --path server/provider`; `buf build --path server/provider`; `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` |
| `citius-core/proto` | FILE/BASIC; IMPORT_USED exception; generates only `store/` | `buf lint`; `buf build`; `buf breaking --against '../.git#ref=main,subdir=proto' --path store` |

Evidence: `api/proto/buf.yaml` (`breaking`, `lint.use`, `lint.except`);
`citius-server/proto/buf.yaml` (`breaking`, `lint.use`, `lint.except`);
`citius-core/proto/buf.yaml` (`breaking`, `lint.use`, `lint.except`).
Server Makefile's header claims buf breaking, but its lint-proto recipe runs only lint:
`citius-server/Makefile` (target `lint-proto`).
Do not silently replace a supported release baseline with HEAD/self-comparison.

## GOLDEN_RULES §7 versus `main`

`citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks) describes six checks and a shared core/server
`make ci` with `.githooks/`. Check each against the repository's `main` before relying on it:

| §7 check / golden rule | On `main` | Treat as |
|---|---|---|
| 1 / R1.5 depguard `grpc-handlers-thin` | Absent: server depguard has only `no-test-deps-in-prod` (`citius-server/.golangci.yml`) | review |
| 2 / R1.1, R2.4 depguard `core-no-adapters` | Absent: core depguard has the leaf, sibling and test-dependency rules only (`citius-core/.golangci.yml`) | review |
| 3 / R2.4 forbidigo gRPC `status.*` | Absent from both forbidigo lists | review; mapper tests in `citius-server/internal/grpc/status/status_test.go` |
| 4 / R2.8 forbidigo `panic` | Absent; forbidigo covers `fmt.Print*`, `fmt.Errorf`, `os.Exit`, `log.Fatal*`/`log.Panic*`, plus revive `deep-exit` | lint for exit/fatal; review for `panic` |
| 5 / R6.1 process IDs in comments | No `golden_rules_diff.py` in core or server | review |
| 6 / R4.5 changed assertions | Same script, absent | review |

Both `.golangci.yml` files enable the same linter set; read `linters.enable` there rather than copying it.
Each CI workflow pins its own golangci-lint version; read it in `citius-core/.github/workflows/ci.yml`
and `citius-server/.github/workflows/ci.yml` (`ci.steps["Install golangci-lint"]`).
Configured formatters are gofmt/goimports; a formatter list is not proof CI runs formatting.
Ruff and mypy selections live in `citius-python-sdk/pyproject.toml` (`tool.ruff`) and
`citius-ui/pyproject.toml` (`tool.ruff`, `tool.mypy`).
Hooks: core has none. Server has `.githooks/pre-push` (runs `make ci`), installed per clone by `make hooks`;
`_hooks-check` only warns. Evidence: `citius-server/.githooks/pre-push`; `citius-server/Makefile` (target `hooks`, target `_hooks-check`).
The hook text suggests bypassing; R6.6 forbids agents doing so. Human approval/staging is review-only.

## Conformance checks and their limits

| Check | What it proves | Limit / evidence |
|---|---|---|
| Buf lint/build, each source tree | Schema compiles and lints with its declared exceptions | Not compatibility; `buf.yaml` per tree |
| Buf FILE breaking against a baseline | Wire compatibility against that baseline only | Local; pick a supported release, not HEAD |
| C `tier1_vocabulary`, `tier1b_surface`, `tier1c_fields`, `tier1c_oneof_tags` | C headers match the pinned descriptor | Pinned snapshot only; `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md` (§ Current pin) |
| C `tier4_abi` | ABI unchanged against a stored baseline | Exits 0 without abidw, without `AGC_ABI_LIB` or without a baseline: `citius-c-api/conformance/tier4_abi_baseline.sh` |

CTest registers Python conformance only when Python 3 can import protobuf and yaml:
`citius-c-api/tests/CMakeLists.txt`. `tier1c_fields` is a token-presence heuristic with declared
blind spots: `citius-c-api/conformance/tier1c_fields.py` (`is_structurally_exempt`).
No remote job results or branch-protection settings are recorded here; report gate outcomes as unconfirmed
unless you ran them.