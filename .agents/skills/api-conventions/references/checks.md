# Checks and exact publication steps

## What is mechanically configured

`api/proto/buf.yaml` is v1; dependencies are Protovalidate and Google APIs.
Vendored google/ is excluded from the module build. Lint is **BASIC**, not STANDARD.
Breaking is FILE, but neither publishing workflow invokes `buf breaking`.
Evidence: `api/proto/buf.yaml` (`version`, `breaking.use`, `lint.use`, `build.excludes`).

List the enabled lint rules with `buf config ls-lint-rules --configured-only` in `api/proto/`.
BASIC covers package/syntax, enum zero/alias/case, field/oneof/message/RPC/service case,
IMPORT_NO_PUBLIC and the PACKAGE_SAME_* language options.

Four exceptions: IMPORT_USED, PACKAGE_DIRECTORY_MATCH, PACKAGE_SAME_DIRECTORY,
PACKAGE_SAME_GO_PACKAGE. They permit the import barrel/legacy imports and the one
wire namespace across directories with distinct Go packages.
Evidence: `api/proto/buf.yaml` (`lint.except`).
Enum value prefixes, `_UNSPECIFIED` spelling, package-version/service suffixes,
RPC-specific request/response naming and comments are not all BASIC checks.
Do not claim a STANDARD rule is enabled merely because the code follows it.

The tracked api tree on main has two workflows and no
Makefile, .golangci.yml, pre-commit config, hooks, pyproject.toml or separate PR test workflow.
Check with `git ls-files`. There is no Go/Ruff/mypy linter configuration for this repo.
No tracked hook suite exists; do not assume one is installed.

## Go workflow, in order

Source: `api/.github/workflows/publish-citius-api-go.yml` (`name`).
Temporary workflow paths below use `$TMPDIR` to denote the runner's temporary directory.

1. Trigger on push to main, push of v* tag, or workflow_dispatch with dry_run=true by default.
2. Checkout api at directory api.
3. Setup Buf with GITHUB_TOKEN.
4. In api/proto run `buf lint`, then `buf generate`.
5. Setup Go at the version pinned in the workflow.
6. For publication, require CITIUS_API_GO_DEPLOY_TOKEN explicitly; never print it.
7. Dry-run: copy api/gen/go to $TMPDIR/citius-api-go-dryrun/gen/go; install tag template;
   write module github.com/agile-crypto/citius-api-go with the workflow's Go version; run tidy/build there.
8. Publishing: checkout agile-crypto/citius-api-go with the deploy token, remove its
   gen tree, copy the entire generated Go tree, install tag-generated-release.yml,
   and recreate the same minimal go.mod.
9. Run `go mod tidy` and `go build ./...` in citius-api-go.
10. Branch generated/SOURCE_REF; stage assembled tree; if unchanged, exit without PR.
11. Commit source SHA/ref, force-push the generated branch, create/update a PR to main.
12. Human merge is required. The installed template tags only merged generated/v* PRs.

Evidence anchors: `api/.github/workflows/publish-citius-api-go.yml` (`on.push`);
`api/.github/workflows/publish-citius-api-go.yml` (`jobs.publish.steps["buf lint"]`);
`api/.github/workflows/publish-citius-api-go.yml` (`jobs.publish.steps["Verify citius-api-go deploy token"]`);
`api/.github/workflows/publish-citius-api-go.yml` (`jobs.publish.steps["Assemble citius-api-go module tree (dry run only)"]`);
`api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["Assemble citius-api-go module tree"].run`);
`api/.github/workflows/publish-citius-api-go.yml` (`jobs.publish.steps["go mod tidy and build"]`);
`api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["Open PR against citius-api-go"].run`);
`api/scripts/templates/tag-citius-api-go-release.yml` (`jobs.tag.if`).
The workflow never directly writes the Go destination main branch.
Its broad PR-create failure handler reports that the PR may already exist;
not every such failure proves an existing PR.

## Python workflow, in order

Source: `api/.github/workflows/publish-citius-api-python.yml` (`name`).

1. Same main/v*/dispatch triggers; dry_run defaults true.
2. Checkout api; setup Buf; setup Python at the version pinned in the workflow.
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

Evidence: `api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Assemble distribution tree"].run`);
`api/.github/workflows/publish-citius-api-python.yml` (`jobs.publish.steps["Build and import generated wheel"]`);
`api/.github/workflows/publish-citius-api-python.yml` (`jobs.publish.steps["Verify citius-api-python deploy token"]`);
`api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Publish generated repository"].run`);
`api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Publish generated repository"].run`);
`api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Publish generated repository"].run`);
`api/scripts/templates/verify-citius-api-python.yml` (`verify.steps["Read and validate provenance"].run`);
`api/scripts/templates/verify-citius-api-python.yml` (`verify.steps["Reject generated-code drift"].run`).
This does not upload to PyPI. It publishes a separate generated Git repository.

## Running the checks locally

Run each command from the stated repository directory with Python, Go and Buf on PATH.

| Cwd | Command | Use |
|---|---|---|
| api/proto | `buf lint` | Same as the publication gate |
| api/proto | `buf build` | Read-only compile |
| api/proto | `buf config ls-lint-rules --configured-only` | Lists the enabled BASIC rules |
| api/proto | `buf config ls-breaking-rules --configured-only` | Lists the FILE rules |
| api/proto | `buf breaking --against '../.git#ref=main,subdir=proto'` | Branch compatibility against main; review, not CI |
| citius-server/proto | `buf lint --path server/provider` | Provider publication lint gate |
| citius-server/proto | `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` | Provider compatibility; review, not CI |
| api | `python3 -B scripts/validate_standard_algorithms.py` | Catalog semantic check; local only |
| api | `python3 -B scripts/test_validate_standard_algorithms.py` | Catalog checker unit tests; local only |
| citius-api-go | `GOWORK=off GOFLAGS=-mod=readonly go build ./...`; `go vet ./...` with same environment | Non-mutating build of the published module |
| citius-provider-go | Same build/vet environment and commands | Non-mutating build of the provider module |

Tool versions are whatever the workflows pin; local versions are not prerequisites.

## Not verified

Full generation/publishing/destination wheel reproducibility is unconfirmed. No remote secret availability,
branch protection, workflow-run status or deployment capability was verified.
Schema dependency commits are locked, but Go/OpenAPI plugin versions and action
revisions are only partly pinned; tidy re-resolves the assembled runtime dependencies.
The old build_proto.sh additionally checks local protoc/plugins and refreshes buf.lock;
neither behavior mirrors CI. Its caas.swagger.json check is also stale.
Evidence: `api/proto/build_proto.sh`.