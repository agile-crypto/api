# api

## About this repo

<!-- Owned by people. Agents propose changes by pull request (factory-knowledge skill). -->

- **Purpose:** The protobuf source of truth for the public Citius API (package `caas.crypto.v1`): seven gRPC services with REST annotations, plus the standard algorithm catalog. It holds no implementation; its workflows generate the Go and Python bindings that the other repos use.
- **Layout:**
  - `proto/services/` - the seven service definitions with HTTP annotations.
  - `proto/messages/` - request and response messages per operation family.
  - `proto/types/` - scopes, templates, algorithm and operation parameters, provider properties.
  - `proto/api.proto` - barrel file that imports everything.
  - `proto/standard_algorithms.json` - the template catalog (data, not schema).
  - `proto/buf.yaml`, `proto/buf.gen.yaml`, `proto/buf.gen.python.yaml` - Buf lint and breaking config, Go and Python generators.
  - `scripts/` - catalog validator and its tests, the Python packager, and `scripts/templates/` (workflows copied into the binding repos).
- **Build and test:** No Makefile. The only CI is two publish workflows, run on push to `main`, `v*` tags or manual dispatch, not on pull requests (`.github/workflows/publish-citius-api-go.yml:10`).
  - `.github/workflows/publish-citius-api-go.yml`: in `proto/`, `buf lint` and `buf generate`; then `go mod tidy` and `go build ./...` on the assembled module; then a PR to citius-api-go.
  - `.github/workflows/publish-citius-api-python.yml`: `buf lint`, `buf generate --template buf.gen.python.yaml`, `scripts/package_python_bindings.py`, wheel build, import check, `pip check`; then a PR to citius-api-python.
  - Not in CI, run by hand: `python3 -B scripts/validate_standard_algorithms.py` and `python3 -B scripts/test_validate_standard_algorithms.py` (both pass at this commit); `buf build` in `proto/` as a read-only compile check.
  - Needs the Buf CLI with network access (remote BSR plugins and deps); Go 1.26 and Python 3.12 for the publish steps. No protoc, cgo or OpenSSL.
- **Uses / used by:** Uses no agile-crypto repo. Generates citius-api-go and citius-api-python; through them it is used by citius-provider-go, citius-core, citius-server, citius-go-sdk, citius-python-sdk and citius-ui. Provider-side protos (`caas.provider.v1`) live in citius-server, not here.
- **Pitfalls:** (hard rules: see the conventions skill's rules below)
  - `gen/` is git-ignored (`.gitignore:1`); never commit generated output. The README layout still lists `gen/` (`README.md:132`).
  - Generate with `buf generate` in `proto/`, as CI does. `proto/build_proto.sh` runs `buf dep update` first (`proto/build_proto.sh:87`), which can change `buf.lock`, and it exits if `protoc` is missing although it does not use it (`proto/build_proto.sh:30`).
  - Go import paths are per directory, e.g. `github.com/agile-crypto/citius-api-go/gen/go/types` (`proto/types/common.proto:7`); the Buf package-directory lint rules are off on purpose (`proto/buf.yaml:14`). Do not run `proto/add_go_package.sh`: it writes an old `github.ibm.com` path (`proto/add_go_package.sh:31`).
  - `FILE` breaking rules are configured (`proto/buf.yaml:5`) but no workflow runs `buf breaking`. Run it yourself on a branch: `buf breaking --against '../.git#ref=main,subdir=proto'` from `proto/`.
  - Trust the `.proto` files over prose: the README RPC counts for `CryptoService` (12) and `CryptoPolicyService` (7) are out of date (`README.md:57`, `README.md:60`); the protos define 13 and 8.
- **Ask the graph:** The graph covers only `scripts/` and the Markdown docs; it does not index the 30 `.proto` files (`graphify-out/GRAPH_REPORT.md`, "Unclassified"). For the schema, read `proto/services/*.proto` first, then the `messages/` and `types/` files they import.
  - `graphify query "how are python bindings packaged" --budget 1500`
  - `graphify explain "validate()"` (the catalog validator in `scripts/validate_standard_algorithms.py`)

<!-- factory-console:skills -->
## Project knowledge

- Design goals of Citius-Agent-Project: [citius-plans/DESIGN_GOALS.md](https://github.com/agile-crypto/citius-plans/blob/HEAD/DESIGN_GOALS.md). Read them before you plan, spec or review a change.
- This repo in Citius-Agent-Project: The abstract crypto API: .proto sources, the algorithm catalog and docs. The contract every other repo follows.. Used by `citius-api-go`, `citius-api-python`, `citius-c-api`.
- People own the "About this repo" section of this file, outside these markers: purpose, layout, build and test, pitfalls.
- Find your way with the code graph before grepping: `graphify update .`, then `graphify query "..."` (`code-graph` skill). `graphify-out/` is local: never commit it.
- Learned something that will still be true next month? Propose it by a small docs-only pull request: facts about this repo go in "About this repo" (outside these markers, which the console rewrites), goals and decisions in the design goals file. Agent memory holds only short working notes.

## Skills

People and agents working here use these skills, kept in `.agents/skills/`. The factory console
installs and updates them from the project's catalog by pull request; change them there, not in this repo.

- `add-algorithm`: Steps to add a cryptographic algorithm to Citius behind a template, with provider support, properties, tests and docs. Use when a card asks for a new algorithm or parameter set.
- `agilecrypto-contracts`: Use before planning, changing or reviewing a Citius interface that crosses repositories: public, provider or storage protobufs, generated bindings, SDK and C consumers, gRPC error mapping and golden rules R1–R6.
- `api-conventions`: Use before changing, planning or reviewing the api repository, Citius's protobuf source of truth. Covers intent-based contracts, Buf rules, validation, generated bindings and release workflows.
- `citius-proto-sync`: Synchronize Citius protobuf contracts, generated Go/Python binding releases and consumers after a public API, provider or storage proto change. Use to review generation, publishing order, import paths, compatibility and source/output drift.
- `code-graph`: Use before grepping or reading many files in a repo: build or refresh the repo's graphify knowledge graph and ask it where something is defined, who calls it, what a change affects and how a flow runs; then read only what it points to.
- `factory-knowledge`: Use at the start of every card and whenever you are unsure what a project wants: where the project's design goals, each repo's facts and rules, the card's own history and your notes live, which one wins, and how to change what agents know (by pull request, never by memory).
- `intent-api-design`: Review Citius RPC, message, domain and SDK changes against the intent-based API: scopes, typed parameters, templates, properties, policy and metadata. Use before planning or reviewing public cryptographic contracts and their consumers.

## Rules

Hard rules for this repo. Each skill's `references/` folder holds the evidence and the exceptions.

### API hard rules

These rules apply to `api`. Evidence, check results and exceptions are in `.agents/skills/api-conventions/references/`.

| ID | Rule | Enforced |
|---|---|---|
| API-1 | Public protos use `caas.crypto.v1` and the existing `citius-api-go/gen/go/{types,messages,services}` paths. Preserve the root barrel's actual `gen/go` layout. | lint/CI; path review |
| API-2 | Do not renumber or reuse published fields/enum values. Reserve removed numbers and names. Run FILE breaking against the supported baseline; reservations alone do not make deletion FILE-compatible. | review; explicit Buf breaking, not CI |
| API-3 | Use PascalCase types/services/RPCs, lower_snake_case fields/oneofs, UPPER_SNAKE_CASE enum values and zero unspecified. Do not enable enum aliases. Preserve existing value prefixes/ranges. | lint/CI; prefix/range review |
| API-4 | Scope denotes caller input shape. Create/transform scope and optional template are independent fields; core requires a concrete scope and policy. Explicit templates must match scope and policy. | review; consumer validation/tests |
| API-5 | Template `AlgorithmDetails` owns algorithm configuration; requests own application inputs; providers own typed `ProviderOutput`. Extend typed families before using vendor escape hatches. | review; partial consumer tests |
| API-6 | Preserve optional/message/oneof presence. Do not synthesize false/default capability claims for unknown values. | review; consumer tests |
| API-7 | Keep required oneof, enum, field and CEL constraints where appropriate. Generation embeds them; only explicit runtime validation enforces them. Review every tightened constraint as a behavior change. | review; explicit runtime validation/tests |
| API-8 | Preserve full `OperationMetadata`: key version, provider output, API version, user context and digest hash. Prehashed verification takes its hash from metadata. User context is not authenticated identity. | review; consumer tests |
| API-9 | Keep algorithm guarantees separate from implementation assurance. `disabled=false` means enabled; matching excludes disabled instances unless requested. | review; consumer tests |
| API-10 | Public Go/Python bindings publish from api workflows. Provider bindings publish from server provider protos. Do not regenerate public copies in SDK/server `gen/` as a replacement. | CI; workflow/consumer review |
| API-11 | Retain `buf.lock` and review generator/dependency updates explicitly. Routine generation must not silently run `buf dep update`. | review |
| API-12 | Retain XOF/batch bounds and independent negative catalog/validation cases. Run catalog scripts as well as Buf checks when catalog semantics change. | review; local tests, not publication CI |
| API-13 | Treat wire package version, source/binding Git tags and artifact `api_version` separately. Record source SHA/ref in publication review. | CI templates; review |
| R1.6 | Put proto/domain conversion in core, not generated bindings or new server-side conversion layers. | review |
| R1.10 | Do not stage the git-ignored `gen/` tree or `graphify-out/`. Generated-only binding repos are the upstream workflow's publication exception. | review; `api/.gitignore` |
| R3.2 | Check that an added field is consumed or explicitly rejected; never promise silent acceptance as support. | review |
| R4.4 | Every new check gets a negative control that fails, then a byte-for-byte restoration. | review |
| R4.5 | Never weaken existing tests to pass. Changed expectations need a traced behavior change; agents do not edit conformance cases. | review |
| R5.5 | Do not log key bytes, PINs or credentials. Use secret references in provider-instance configuration, not per-operation credential values; the server rejects `CreateKeyRequest.provider_configuration`. | review |
| R6.1 | Comments explain semantics and rationale. Do not add plan/ticket IDs or phase/next-commit notes to code. | review here; no local comment hook |
| R6.6 | Stage explicit paths; do not bypass hooks or amend; push only when asked. Use actual publication checks here, not nonexistent `make ci`. | review |

More rules: `.agents/skills/add-algorithm/RULES.md`, `.agents/skills/agilecrypto-contracts/RULES.md`.
<!-- /factory-console:skills -->
