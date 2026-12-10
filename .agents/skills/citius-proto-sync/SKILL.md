---
name: citius-proto-sync
description: "Synchronize Citius protobuf contracts, generated Go/Python binding releases and consumers after a public API, provider or storage proto change. Use to review generation, publishing order, import paths, compatibility and source/output drift."
---
# Proto sync

Source snapshot: `api@60aa503`, `citius-api-go@05b60d9`,
`citius-provider-go@f185551`, `citius-server@7df13bd`.
All source/config paths below are relative to the Citius workspace root.

## 1. Choose the source owner

| Change | Source / generator | Destination / consumers |
|---|---|---|
| Public caas.crypto.v1 | `api/proto/`; `buf.gen.yaml` and `buf.gen.python.yaml` inside proto/ | `citius-api-go/gen/go`; separate citius-api-python distribution; core/server/Go SDK/Python SDK/UI consumers |
| Provider caas.provider.v1 | `citius-server/proto/server/provider/`; server proto/buf.gen.yaml | `citius-provider-go/gen/provider`; core port and server providers |
| Core storage caas.storage.v1 | `citius-core/proto/store/`; core proto/buf.gen.yaml | `citius-core/store`; core/storage adapters |

Never hand-edit generated files. Fix the owning source or generator.
Not every .proto belongs in api. Do not copy public Go bindings into SDK/server
gen directories as a substitute for releasing/updating citius-api-go.
The Python SDK consumes citius-api-python, not a SDK-local protobuf tree.
No C binding generator exists in the reviewed public/provider Buf templates.
Evidence: `api/proto/buf.gen.yaml:3`; `api/proto/buf.gen.python.yaml:4`;
`citius-server/proto/server/provider/identity.proto:4`; `citius-core/proto/store/key.proto:4`;
`citius-python-sdk/README.md:5`.

## 2. Validate compatibility before generation

Run in the stated source directory. Generation commands in later sections write
output and must not be run as read-only checks.

| Cwd | Exact command / check |
|---|---|
| api/proto | `buf lint` and `buf build` |
| api/proto | `buf breaking --against '../.git#ref=main,subdir=proto'` |
| citius-server/proto | `buf lint --path server/provider` and `buf build --path server/provider` |
| citius-server/proto | `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` |

These commands were confirmed. api/server configure BASIC lint with IMPORT_USED,
PACKAGE_DIRECTORY_MATCH, PACKAGE_SAME_DIRECTORY and PACKAGE_SAME_GO_PACKAGE exceptions;
breaking is FILE. Their publication workflows do not run breaking checks.
The current api branch fails FILE against main for removed provider_configuration
and extractable fields; reservations prevent reuse, not FILE deletion failures.
A self-comparison against HEAD is not compatibility proof.
Evidence: `api/proto/buf.yaml:7`; `api/proto/buf.yaml:10`;
`api/proto/messages/key_management.proto:99`; `api/proto/messages/key_management.proto:167`.

For catalog changes run the existing validator and stdlib tests from api:
`python3 -B scripts/validate_standard_algorithms.py` and
`python3 -B scripts/test_validate_standard_algorithms.py`.
They are currently blocked by an unrelated local syntax error at
`api/scripts/populate_standard_algorithm_metadata.py:242`; report it, do not mask it.

## 3. Public Go publication

Source workflow: `api/.github/workflows/publish-citius-api-go.yml`.

1. Source main push, v* tag or dispatch triggers publication; dispatch defaults dry_run=true.
2. In api/proto run `buf lint`, then `buf generate` with proto/buf.gen.yaml.
3. Go/gRPC/gateway output is api/gen/go; OpenAPI is api/gen/openapi/crypto_service.swagger.json.
4. Workflow copies api/gen/go to citius-api-go/gen/go, installs the release template,
   recreates module github.com/agile-crypto/citius-api-go with Go 1.26, then runs
   `go mod tidy` and `go build ./...` in the assembled destination.
5. Workflow opens/updates generated/SOURCE_REF against destination main and records
   SOURCE_SHA. It does not directly push Go destination main.
6. Once installed, the tag template tags a merged generated/v* PR at its merge SHA;
   generated/main does not create a version release.

Evidence: `api/.github/workflows/publish-citius-api-go.yml:11`;
`api/.github/workflows/publish-citius-api-go.yml:37`;
`api/.github/workflows/publish-citius-api-go.yml:92`;
`api/.github/workflows/publish-citius-api-go.yml:104`;
`api/.github/workflows/publish-citius-api-go.yml:120`;
`api/scripts/templates/tag-citius-api-go-release.yml:14`.
The current local destination branch lacks that installed tag workflow.
Do not infer deployment/runtime correctness from a generated module build.

## 4. Public Python publication

Source workflow: `api/.github/workflows/publish-citius-api-python.yml`.

1. Same main/v*/dispatch triggers and dry-run default; setup Python 3.12.
2. In api/proto run `buf lint` and `buf generate --template buf.gen.python.yaml`.
3. Remote Python/pyi v36.1 include imports; gRPC v1.84.0; clean=true affects target output.
4. Run package_python_bindings.py with generated-dir api/gen/python, schema-root
   api/proto, license api/LICENSE, both Python workflow templates, a fresh output-dir,
   version, source-repository agile-crypto/api, full source-revision and source-ref.
5. Packager creates citius_api namespaced imports, .pyi/py.typed, dependency metadata,
   license and PROVENANCE.json. It is the namespaced distribution, not raw gen/python,
   that consumers install.
6. Workflow builds/installs a wheel, imports four representative bindings and runs pip check.
7. Version is v ref without v, otherwise 0.0.0.dev0+first12SourceSHA.
8. First publication can bootstrap an absent destination main directly. Later runs
   open generated/SOURCE_REF PRs; the installed tag template verifies provenance before tagging.
9. Installed verify-generated.yml validates provenance, regenerates its recorded API
   SHA and diffs the full distribution on PR/main push. It is not a nightly main-drift job.

Evidence: `api/.github/workflows/publish-citius-api-python.yml:45`;
`api/.github/workflows/publish-citius-api-python.yml:55`;
`api/.github/workflows/publish-citius-api-python.yml:67`;
`api/.github/workflows/publish-citius-api-python.yml:79`;
`api/.github/workflows/publish-citius-api-python.yml:139`;
`api/.github/workflows/publish-citius-api-python.yml:147`;
`api/scripts/package_python_bindings.py:112`; `api/scripts/package_python_bindings.py:185`;
`api/scripts/templates/verify-citius-api-python.yml:70`; `api/scripts/templates/verify-citius-api-python.yml:111`.
This workflow publishes a generated Git repository, not a PyPI upload.

## 5. Provider and storage generation

Provider workflow: `citius-server/.github/workflows/publish-citius-provider-go.yml`.
It triggers on provider-v* source tags or dispatch, not ordinary server main/v* pushes.
In server/proto it runs `buf lint --path server/provider` then
`buf generate --path server/provider`. It copies server/gen/go/server/provider to
citius-provider-go/gen/provider, recreates go.mod (Go 1.26), runs tidy/build and
opens generated/SOURCE_REF to main. After human merge, destination v* tag drops
the provider- prefix; this workflow installs no automatic provider tag template.
Evidence: `citius-server/.github/workflows/publish-citius-provider-go.yml:17`;
`citius-server/.github/workflows/publish-citius-provider-go.yml:43`;
`citius-server/.github/workflows/publish-citius-provider-go.yml:47`;
`citius-server/.github/workflows/publish-citius-provider-go.yml:85`;
`citius-server/.github/workflows/publish-citius-provider-go.yml:124`.

Server `make proto` runs the broader `buf generate --path server`; core `make proto`
runs `buf generate --path store` from core/proto and outputs core/store.
These are not public API generation paths.
Evidence: `citius-server/Makefile:206`; `citius-core/Makefile:116`.
Do not run the old server proto-update-api helper unchanged: it clones main from
the configured IBM URL and rewrites public go_package to server/gen/go/api,
contradicting the current citius-api-go dependency layout.
Evidence: `citius-server/Makefile:213`; `citius-server/proto/scripts/update_api_proto.py:119`;
`citius-server/proto/scripts/update_api_proto.py:296`.

## 6. Update consumers and verify actual imports

Public consumers import citius-api-go/gen/go/{types,messages,services}; the barrel
package api is physically at gen/go, not a gen/go/api subdirectory.
Core uses citius-api-go/gen/go/types; server providers/core port use
citius-provider-go/gen/provider. Python consumers import citius_api.* via
citius-api-python; the Python SDK pins a full generated-repo commit.
Evidence: `citius-core/types.go:6`; `citius-core/provider/backend.go:31`;
`citius-server/internal/provider/software/provider.go:13`;
`citius-api-go/gen/go/api.pb.go:9`; `citius-python-sdk/pyproject.toml:14`.

Publish public bindings first when a provider contract requires new shared types;
publish provider bindings next, then update/test core, server and SDK consumers.
For generated modules, confirmed read-only local checks are
`GOWORK=off GOFLAGS=-mod=readonly go build ./...` and `go vet ./...` with the same environment.
Current provider-go still replaces API v0.1.0 with ../citius-api-go: that successful
local build is not proof of independent release resolution.
Generated key_context cites a source absent from current server/proto; generated
context/constraints/exportability fields also exceed source. Reconcile before release.
Evidence: `citius-provider-go/go.mod:23`; `citius-provider-go/gen/provider/key_context.pb.go:5`;
`citius-provider-go/gen/provider/key_management.pb.go:46`.

## 7. Commit/release discipline

Source repos keep gen/ and graphify-out/ out of commits. Upstream workflows
necessarily commit generated-only destination gen trees; this is the scoped
publication exception to R1.10. Never hand-edit those generated files.
Record source SHA/ref and relevant source PR links when coordinating consumer PRs;
there is no verified mandatory api#123 naming parser or universal one-PR-per-repo rule.
No integrator nightly universal drift checker was found in the reviewed workflows.
Do not claim remote release checks, secret permissions or unrun generation succeeded.
Stage explicit paths, do not bypass hooks/amend, and push/tag only when asked.
