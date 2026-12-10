---
name: citius-proto-sync
description: "Synchronize Citius protobuf contracts, generated Go/Python binding releases and consumers after a public API, provider or storage proto change. Use to review generation, publishing order, import paths, compatibility and source/output drift."
---
# Proto sync

Evidence is each repo's default branch.
All source/config paths below are relative to the Citius workspace root.

## 1. Choose the source owner

| Change | Source / generator | Destination / consumers |
|---|---|---|
| Public caas.crypto.v1 | `api/proto/`; `buf.gen.yaml` and `buf.gen.python.yaml` inside proto/ | `citius-api-go/gen/go`; separate citius-api-python distribution; core/server/Go SDK/Python SDK/UI consumers |
| Provider caas.provider.v1 | `citius-server/proto/server/provider/`; server proto/buf.gen.yaml | `citius-provider-go/gen/provider`; core port and server providers |
| Core storage caas.storage.v1 | `citius-core/proto/store/`; core proto/buf.gen.yaml | `citius-core/store`; core/storage adapters |

Never hand-edit generated files. Fix the owning source or generator.
Not every .proto belongs in api. `citius-server/proto/api/` and `citius-core/proto/api/`
are source-only copies kept for import resolution; they generate no Go there.
Do not copy public Go bindings into SDK/server gen directories as a substitute for
releasing/updating citius-api-go.
The Python SDK consumes citius-api-python, not a SDK-local protobuf tree.
No C binding generator exists in the public/provider Buf templates.
Evidence: `api/proto/buf.gen.yaml` (`plugins`); `api/proto/buf.gen.python.yaml` (`plugins`);
`citius-server/Makefile` (target `proto`); `citius-core/proto/buf.yaml` (`lint.except`);
`citius-server/proto/server/provider/identity.proto`; `citius-core/proto/store/key.proto`;
`citius-python-sdk/README.md` (§ citius-python-sdk).

## 2. Validate compatibility before generation

Run in the stated source directory. Generation commands in later sections write
output and must not be run as read-only checks.

| Cwd | Exact command / check |
|---|---|
| api/proto | `buf lint` and `buf build` |
| api/proto | `buf breaking --against '../.git#ref=main,subdir=proto'` |
| citius-server/proto | `buf lint --path server/provider` and `buf build --path server/provider` |
| citius-server/proto | `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` |

api and server configure BASIC lint with IMPORT_USED,
PACKAGE_DIRECTORY_MATCH, PACKAGE_SAME_DIRECTORY and PACKAGE_SAME_GO_PACKAGE exceptions;
breaking is FILE. No workflow runs breaking checks: the publication workflows run
`buf lint` only, and server CI runs `make proto` (generation) only.
`provider_configuration` (`CreateKeyRequest`) and `extractable` (`KeyMetadata`) are live
fields on main; removing one needs a `reserved` entry and still fails FILE breaking.
A self-comparison against HEAD is not compatibility proof.
Evidence: `api/proto/buf.yaml` (`breaking.use`, `lint.use`); `citius-server/proto/buf.yaml` (`lint.except`);
`citius-server/.github/workflows/ci.yml` (step `Generate proto code`);
`api/proto/messages/key_management.proto` (`CreateKeyRequest`, `KeyMetadata`).

For catalog changes run the existing validator and stdlib tests from api:
`python3 -B scripts/validate_standard_algorithms.py` and
`python3 -B scripts/test_validate_standard_algorithms.py`.

## 3. Public Go publication

Source workflow: `api/.github/workflows/publish-citius-api-go.yml`.

1. Source main push, v* tag or dispatch triggers publication; dispatch defaults dry_run=true.
2. In api/proto run `buf lint`, then `buf generate` with proto/buf.gen.yaml.
3. Go/gRPC/gateway output is api/gen/go; OpenAPI is api/gen/openapi/crypto_service.swagger.json.
4. Workflow copies api/gen/go to citius-api-go/gen/go, installs the release template,
   recreates module github.com/agile-crypto/citius-api-go with the Go version the
   workflow pins, then runs `go mod tidy` and `go build ./...` in the assembled destination.
5. Workflow opens/updates generated/SOURCE_REF against destination main and records
   SOURCE_SHA. It does not directly push Go destination main.
6. The installed tag workflow tags a merged generated/v* PR at its merge SHA;
   generated/main does not create a version release.

Evidence: `api/.github/workflows/publish-citius-api-go.yml` (`on.push`);
`api/.github/workflows/publish-citius-api-go.yml` (step `buf lint`);
`api/.github/workflows/publish-citius-api-go.yml` (step `Assemble citius-api-go module tree`);
`api/.github/workflows/publish-citius-api-go.yml` (step `go mod tidy and build`);
`api/.github/workflows/publish-citius-api-go.yml` (step `Open PR against citius-api-go`);
`api/scripts/templates/tag-citius-api-go-release.yml` (`jobs.tag.if`);
`citius-api-go/.github/workflows/tag-generated-release.yml` (installed copy).
Do not infer deployment/runtime correctness from a generated module build.

## 4. Public Python publication

Source workflow: `api/.github/workflows/publish-citius-api-python.yml`.

1. Same main/v*/dispatch triggers and dry-run default; sets up the Python version it pins.
2. In api/proto run `buf lint` and `buf generate --template buf.gen.python.yaml`.
3. Remote python/pyi plugins include imports; plugin versions are pinned in
   `api/proto/buf.gen.python.yaml`; clean=true affects target output.
4. Run package_python_bindings.py with generated-dir api/gen/python, schema-root
   api/proto, license api/LICENSE, both Python workflow templates, a fresh output-dir,
   version, source-repository agile-crypto/api, full source-revision and source-ref.
5. Packager creates citius_api namespaced imports, .pyi/py.typed, dependency metadata,
   license and PROVENANCE.json. It is the namespaced distribution, not raw gen/python,
   that consumers install.
6. Workflow builds/installs a wheel, imports representative bindings and runs pip check.
7. Version is v ref without v, otherwise 0.0.0.dev0+first12SourceSHA.
8. First publication can bootstrap an absent destination main directly. Later runs
   open generated/SOURCE_REF PRs; the installed tag template verifies provenance before tagging.
9. Installed verify-generated.yml validates provenance, regenerates its recorded API
   SHA and diffs the full distribution on PR/main push. It is not a nightly main-drift job.

Evidence: `api/.github/workflows/publish-citius-api-python.yml` (step `Generate Python bindings`);
`api/.github/workflows/publish-citius-api-python.yml` (step `Select package version`);
`api/.github/workflows/publish-citius-api-python.yml` (step `Assemble distribution tree`);
`api/.github/workflows/publish-citius-api-python.yml` (step `Build and import generated wheel`);
`api/.github/workflows/publish-citius-api-python.yml` (step `Publish generated repository`);
`api/scripts/package_python_bindings.py` (`assemble`);
`api/scripts/templates/verify-citius-api-python.yml` (steps `Checkout recorded API revision`, `Reject generated-code drift`);
`citius-api-python/.github/workflows/verify-generated.yml`; `citius-api-python/PROVENANCE.json`.
This workflow publishes a generated Git repository, not a PyPI upload.

## 5. Provider and storage generation

Provider workflow: `citius-server/.github/workflows/publish-citius-provider-go.yml`.
It triggers on provider-v* source tags or dispatch, not ordinary server main/v* pushes.
In server/proto it runs `buf lint --path server/provider` then
`buf generate --path server/provider`. It copies server/gen/go/server/provider to
citius-provider-go/gen/provider, recreates go.mod (Go version pinned in the workflow),
runs tidy/build and opens generated/SOURCE_REF to main. After human merge, the PR body
asks for a destination v* tag without the provider- prefix; citius-provider-go has no
automatic tag workflow.
Evidence: `citius-server/.github/workflows/publish-citius-provider-go.yml` (`on.push.tags`);
`citius-server/.github/workflows/publish-citius-provider-go.yml` (step `buf lint`);
`citius-server/.github/workflows/publish-citius-provider-go.yml` (step `buf generate`);
`citius-server/.github/workflows/publish-citius-provider-go.yml` (step `Assemble citius-provider-go module tree`);
`citius-server/.github/workflows/publish-citius-provider-go.yml` (step `Open PR against citius-provider-go`).

Server `make proto` runs the broader `buf generate --path server` (server CI runs it too).
Core has no Makefile: from `citius-core/proto`, `buf generate --path store` writes
`citius-core/store` per its buf.gen.yaml, and no core workflow regenerates or diffs it.
These are not public API generation paths.
Evidence: `citius-server/Makefile` (target `proto`); `citius-core/proto/buf.gen.yaml`;
`citius-core/.github/workflows/ci.yml`.
Do not run the old server proto-update-api helper unchanged: it clones api main from
the Makefile's IBM GitHub URL, rewrites public go_package to citius-server/gen/go/api
and runs an unscoped `buf generate`, contradicting the citius-api-go dependency layout.
Evidence: `citius-server/Makefile` (target `proto-update-api`); `citius-server/scripts/update_api_proto.sh`;
`citius-server/proto/scripts/update_api_proto.py` (`step_add_go_packages_and_fix_imports`).

## 6. Update consumers and verify actual imports

Public consumers import citius-api-go/gen/go/{types,messages,services}; the barrel
package api is physically at gen/go, not a gen/go/api subdirectory.
Core uses citius-api-go/gen/go/types; server providers/core port use
citius-provider-go/gen/provider. Python consumers import citius_api.* via
citius-api-python; the Python SDK pins a full generated-repo commit.
Evidence: `citius-core/go.mod`; `citius-core/provider/backend.go`;
`citius-server/internal/provider/software/provider.go`;
`citius-api-go/gen/go/api.pb.go`; `citius-python-sdk/pyproject.toml` (`project`).

Publish public bindings first when a provider contract requires new shared types;
publish provider bindings next, then update/test core, server and SDK consumers.
For generated modules, read-only local checks are
`GOWORK=off GOFLAGS=-mod=readonly go build ./...` and `go vet ./...` with the same environment.
The provider workflow's `go mod tidy` resolves citius-api-go at publication time, so
citius-provider-go can pin an older public release than core or server. Compare the
citius-api-go pins in `citius-provider-go/go.mod`, `citius-core/go.mod` and
`citius-server/go.mod` when a provider contract needs new public types.
Evidence: `citius-provider-go/go.mod`; `citius-server/.github/workflows/publish-citius-provider-go.yml` (step `go mod tidy and build`).

## 7. Commit/release discipline

Source repos keep gen/ and graphify-out/ out of commits (`api/.gitignore` ignores gen/).
Upstream workflows necessarily commit generated-only destination gen trees; this is the
scoped publication exception to R1.10 in `citius-plans/GOLDEN_RULES.md`. Never hand-edit
those generated files.
Record source SHA/ref and relevant source PR links when coordinating consumer PRs;
there is no mandatory api#123 naming parser or universal one-PR-per-repo rule.
No nightly drift checker exists in these workflows.
Do not claim remote release checks, secret permissions or unrun generation succeeded.
Stage explicit paths, do not bypass hooks/amend, and push/tag only when asked.
