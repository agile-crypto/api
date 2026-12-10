# Checks and exact publication steps

## What is mechanically configured

`api/proto/buf.yaml` is v1; dependencies are Protovalidate and Google APIs.
Vendored google/ is excluded from the module build. Lint is **BASIC**, not STANDARD.
Breaking is FILE, but neither publishing workflow invokes `buf breaking`.
Evidence: `api/proto/buf.yaml:1`; `api/proto/buf.yaml:7`; `api/proto/buf.yaml:10`; `api/proto/buf.yaml:21`.

Confirmed enabled lint rules with Buf 1.73.0:

| Category | Enabled IDs |
|---|---|
| Package/syntax | DIRECTORY_SAME_PACKAGE, PACKAGE_DEFINED, PACKAGE_LOWER_SNAKE_CASE, SYNTAX_SPECIFIED |
| Enums | ENUM_FIRST_VALUE_ZERO, ENUM_NO_ALLOW_ALIAS, ENUM_PASCAL_CASE, ENUM_VALUE_UPPER_SNAKE_CASE |
| Fields/types/RPCs | FIELD_LOWER_SNAKE_CASE, MESSAGE_PASCAL_CASE, ONEOF_LOWER_SNAKE_CASE, RPC_PASCAL_CASE, SERVICE_PASCAL_CASE |
| Imports | IMPORT_NO_PUBLIC |
| Other language options | PACKAGE_SAME_CSHARP_NAMESPACE, PACKAGE_SAME_JAVA_MULTIPLE_FILES, PACKAGE_SAME_JAVA_PACKAGE, PACKAGE_SAME_PHP_NAMESPACE, PACKAGE_SAME_RUBY_PACKAGE, PACKAGE_SAME_SWIFT_PREFIX |

Four exceptions: IMPORT_USED, PACKAGE_DIRECTORY_MATCH, PACKAGE_SAME_DIRECTORY,
PACKAGE_SAME_GO_PACKAGE. They permit the import barrel/legacy imports and the one
wire namespace across directories with distinct Go packages.
Evidence: `api/proto/buf.yaml:13`; `api/proto/buf.yaml:16`.
Enum value prefixes, `_UNSPECIFIED` spelling, package-version/service suffixes,
RPC-specific request/response naming and comments are not all BASIC checks.
Do not claim a STANDARD rule is enabled merely because the code follows it.

The reviewed tracked api inventory contains 51 files, two workflows and no
Makefile, .golangci.yml, pre-commit config, hooks, pyproject.toml or separate PR test workflow.
There is no enabled Go/Ruff/mypy linter catalog to list for this repo.
`git config --get core.hooksPath` returned unset in all three assigned repos.
Git-internal hooks may exist, but no installed enforcing suite was confirmed.

## Go workflow, in order

Source: `api/.github/workflows/publish-citius-api-go.yml:1`.
Temporary workflow paths below use `$TMPDIR` to denote the runner's temporary directory.

1. Trigger on push to main, push of v* tag, or workflow_dispatch with dry_run=true by default.
2. Checkout api at directory api using actions/checkout@v6.
3. Setup Buf with bufbuild/buf-setup-action@v1 and GITHUB_TOKEN.
4. In api/proto run `buf lint`, then `buf generate`.
5. Setup Go 1.26 using actions/setup-go@v5.
6. For publication, require CITIUS_API_GO_DEPLOY_TOKEN explicitly; never print it.
7. Dry-run: copy api/gen/go to $TMPDIR/citius-api-go-dryrun/gen/go; install tag template;
   write module github.com/agile-crypto/citius-api-go with go 1.26; run tidy/build there.
8. Publishing: checkout agile-crypto/citius-api-go with the deploy token, remove its
   gen tree, copy the entire generated Go tree, install tag-generated-release.yml,
   and recreate the same minimal go.mod.
9. Run `go mod tidy` and `go build ./...` in citius-api-go.
10. Branch generated/SOURCE_REF; stage assembled tree; if unchanged, exit without PR.
11. Commit source SHA/ref, force-push the generated branch, create/update a PR to main.
12. Human merge is required. The installed template tags only merged generated/v* PRs.

Evidence anchors: `api/.github/workflows/publish-citius-api-go.yml:11`;
`api/.github/workflows/publish-citius-api-go.yml:37`;
`api/.github/workflows/publish-citius-api-go.yml:50`;
`api/.github/workflows/publish-citius-api-go.yml:60`;
`api/.github/workflows/publish-citius-api-go.yml:92`;
`api/.github/workflows/publish-citius-api-go.yml:104`;
`api/.github/workflows/publish-citius-api-go.yml:120`;
`api/scripts/templates/tag-citius-api-go-release.yml:14`.
The workflow never directly writes the Go destination main branch.
Its broad PR-create failure handler reports that the PR may already exist;
not every such failure proves an existing PR.

## Python workflow, in order

Source: `api/.github/workflows/publish-citius-api-python.yml:1`.

1. Same main/v*/dispatch triggers; dry_run defaults true.
2. Checkout api; setup Buf; setup Python 3.12 using actions/setup-python@v6.
3. In api/proto run `buf lint` and `buf generate --template buf.gen.python.yaml`.
4. Select package version from source ref: strip v or use 0.0.0.dev0+SHA-prefix.
5. Run `python api/scripts/package_python_bindings.py` with:

| Argument | Exact workflow value |
|---|---|
| --generated-dir | api/gen/python |
| --schema-root | api/proto |
| --license-file | api/LICENSE |
| --verification-workflow | api/scripts/templates/verify-citius-api-python.yml |
| --release-workflow | api/scripts/templates/tag-citius-api-python-release.yml |
| --output-dir | $TMPDIR/citius-api-python-package; must not already exist |
| --version | PACKAGE_VERSION from the previous step |
| --source-repository | agile-crypto/api |
| --source-revision | Full SOURCE_SHA |
| --source-ref | SOURCE_REF |

6. Install build; `python -m build --wheel --outdir "$TMPDIR/citius-api-python-dist" "$TMPDIR/citius-api-python-package"`.
7. Create fresh venv, install wheel, import the four representative modules, run pip check.
8. Remove build/egg-info artifacts from the distribution tree.
9. For publication require CITIUS_API_PYTHON_DEPLOY_TOKEN explicitly.
10. Initialize destination checkout and fetch main if present; otherwise create orphan main.
11. Replace all destination content except .git with the assembled distribution.
12. Bootstrap case pushes main and exits. Later runs commit/force-push generated/SOURCE_REF and open a PR.
13. Installed verify-generated.yml validates provenance, regenerates that source SHA,
    compares the distribution, then builds/imports/checks its wheel on PR and main push.
14. Installed tag template verifies matching provenance/package version before tagging a merged generated/v* PR.

Evidence: `api/.github/workflows/publish-citius-api-python.yml:67`;
`api/.github/workflows/publish-citius-api-python.yml:79`;
`api/.github/workflows/publish-citius-api-python.yml:102`;
`api/.github/workflows/publish-citius-api-python.yml:124`;
`api/.github/workflows/publish-citius-api-python.yml:139`;
`api/.github/workflows/publish-citius-api-python.yml:147`;
`api/scripts/templates/verify-citius-api-python.yml:33`;
`api/scripts/templates/verify-citius-api-python.yml:111`.
This does not upload to PyPI. It publishes a separate generated Git repository.

## Running the checks locally

Run each command from the stated repository directory with Python, Go and Buf on PATH.

| Cwd | Command | Result |
|---|---|---|
| api/proto | `buf lint` | Pass |
| api/proto | `buf build` | Pass |
| api/proto | `buf config ls-lint-rules --configured-only` | 20 rules confirmed |
| api/proto | `buf config ls-breaking-rules --configured-only` | FILE rules confirmed |
| api/proto | `buf breaking --against '../.git#ref=main,subdir=proto'` | Exit 100; six removed-field/message diagnostics in key_management.proto |
| api/proto | `buf breaking --against '../.git#ref=HEAD,subdir=proto'` | Pass; self-baseline only, not release compatibility proof |
| citius-server/proto | `buf lint --path server/provider` | Pass |
| citius-server/proto | `buf build --path server/provider` | Pass |
| citius-server/proto | `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` | Pass; does not compare generated provider HEAD |
| api | `python3 -B scripts/validate_standard_algorithms.py` | Entry confirmed using configured Python 3.14.7; SyntaxError at generator line 242 |
| api | `python3 -B scripts/test_validate_standard_algorithms.py` | Same import blocker; no tests ran |
| citius-api-go | `GOWORK=off GOFLAGS=-mod=readonly go list -f '{{.ImportPath}} {{.Imports}}' ./...` | Four actual packages confirmed |
| citius-api-go | `GOWORK=off GOFLAGS=-mod=readonly go build ./...`; `go vet ./...` with same environment | Pass |
| citius-provider-go | Same list/build/vet environment and commands | Pass, but current go.mod resolves a sibling api-go replacement |

The observed baseline used Python 3.14.7, Go 1.26.0 and Buf 1.73.0.
These versions are observations, not prerequisites imposed on users.

## Not verified

Full generation/publishing/destination wheel reproducibility is unconfirmed. No remote secret availability,
branch protection, workflow-run status or deployment capability was verified.
Schema dependency commits are locked, but Go/OpenAPI plugin versions and action
revisions are only partly pinned; tidy re-resolves the assembled runtime dependencies.
The old build_proto.sh additionally checks local protoc/plugins and refreshes buf.lock;
neither behavior mirrors CI. Its caas.swagger.json check is also stale.
Evidence: `api/proto/build_proto.sh:30`; `api/proto/build_proto.sh:87`; `api/proto/build_proto.sh:99`.