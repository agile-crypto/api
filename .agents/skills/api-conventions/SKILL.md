---
name: api-conventions
description: "Use before changing, planning or reviewing the api repository, Citius's protobuf source of truth. Covers intent-based contracts, Buf rules, validation, generated bindings and release workflows."
---

# API conventions

## Scope

`api` owns the public protobuf specification, not a running crypto service.
Its first-party wire package is `caas.crypto.v1`.
`citius-api-go` and `citius-api-python` distribute generated bindings.
Provider-side protos belong to `citius-server/proto/server/provider/`.
Storage protos belong to their owning implementation repositories.

Snapshot: `api@60aa503`.
The checkout is on `feature/pkcs11-provider`, not `main`.
An existing syntax error blocks the catalog scripts; do not fix it as part of unrelated documentation work.
Source and enforcement evidence is in the references below.

## Layout

| Path | Owns | May depend on |
|---|---|---|
| `proto/api.proto` | Import barrel; no service implementation | Public types, messages and services |
| `proto/types/` | Scopes, algorithm configuration, templates, provider properties | Other types, protobuf well-known types, Protovalidate |
| `proto/messages/` | Operation-family request/response contracts | Types and shared messages, including metadata and key metadata |
| `proto/services/` | Seven services and their HTTP annotations; some discovery/provider messages | Public types/messages and Google HTTP annotations |
| `proto/standard_algorithms.json` | Concrete templates and derived catalog metadata | The typed public schema |
| `proto/buf.yaml`, `buf.lock` | Module dependencies, lint and compatibility configuration | Buf Schema Registry dependencies |
| `proto/buf.gen*.yaml` | Go/gateway/OpenAPI and Python generation | Remote Buf plugins |
| `scripts/` | Catalog tools, Python packaging and destination workflow templates | Python stdlib; generated inputs |
| `.github/workflows/` | Generate, validate and publish binding updates | Buf, Go/Python, destination repositories |
| `gen/` | Ignored local Go, OpenAPI and Python outputs | Generator inputs; never handwritten logic |
| `docs/`, `wiki/`, `README.md` | Design rationale and examples | Schema facts; prose is not authoritative |

`api/wiki/` is ignored. The separately versioned wiki is `api.wiki/` at the workspace root.
There is no repository-local Go application layer, repository pattern or depguard configuration.
Do not import core, server, SDK or provider implementation code into this contract layer.

## Before you change code

1. Read `citius-plans/GOLDEN_RULES.md` from the workspace root.
2. Read the changed proto and its imports, then the relevant design pages.
3. Prefer schema/code over stale prose; record disagreements rather than copying old examples.
4. Use `proto/types/common.proto` for current scope names. Disk encryption is not AEAD.
5. Compare the candidate with `main` and the supported release contract before assigning field numbers.
6. Trace consumers of the affected generated type. Core uses `citius-api-go/gen/go/types`.
7. Verify the implementation consumes a new field or rejects it explicitly; a proto addition is not an implementation.
8. Check whether the change belongs in public API, provider contract, catalog data or storage.
9. Review runtime validation separately from schema annotations and Buf compilation.
10. Plan source publication first, binding releases next, then consumer dependency updates.

`ScopeSpecification` selects one primitive. `CreateKeyRequest.scope_spec` and optional
`template_id` are separate fields, not a `key_specification` oneof.
The current core requires a policy and a concrete scope even with an explicit template.
Per-operation parameters acknowledge input shape: `NoParams`, AAD, context, tweak or KDF inputs.
A caller cannot replace template-owned key sizes or provider-generated nonces with request knobs.

## Before you commit

Run commands from `api/` unless the table states otherwise.
The generation commands below describe CI and write output; use a disposable checkout for read-only review.
Generation and publication outcomes remain unconfirmed.

| Command | Purpose / status |
|---|---|
| In `proto/`: `buf lint` | Publication CI gate; passed locally with Buf 1.73.0 |
| In `proto/`: `buf build` | Confirmed read-only compile check; passed locally |
| In `proto/`: `buf breaking --against '../.git#ref=main,subdir=proto'` | Confirmed review check, NOT CI; currently fails with six diagnostics |
| In `proto/`: `buf generate` | Exact Go/gateway/OpenAPI CI generation command |
| In `proto/`: `buf generate --template buf.gen.python.yaml` | Exact Python CI generation command |
| `python3 -B scripts/validate_standard_algorithms.py` | Confirmed catalog check; currently blocked by the existing syntax error |
| `python3 -B scripts/test_validate_standard_algorithms.py` | Confirmed stdlib unit-test entry point; same existing blocker |
| In the assembled Go module: `go mod tidy` then `go build ./...` | Exact publication gate; assembly must be outside the source checkout |

There is no `make ci`, PR-check workflow, tracked hook suite, Ruff configuration or mypy gate here.
The Python workflow also packages a wheel, imports representative bindings and runs `pip check`.
Read [checks](./references/checks.md) for every workflow step and validation limitation.
Do not substitute `./proto/build_proto.sh` for the locked CI flow: it runs `buf dep update`.
Keep `gen/` and `graphify-out/` out of source commits.
Generated-only repositories are a documented publication exception to R1.10.
Stage explicit source/config paths; do not bypass hooks, amend or push without a request.

## Most important rules

1. **API-1:** Preserve the wire namespace and the actual directory-specific Go import paths.
2. **API-2:** Never reuse or renumber published fields or enum values; retain reserved numbers and names.
3. **API-3:** Keep PascalCase types/RPCs, snake_case fields and prefixed uppercase enum values with zero unspecified.
4. **API-4:** Scope is an input-shape contract; template pinning does not bypass scope or policy checks.
5. **API-5:** Keep typed algorithm configuration, caller inputs and provider outputs separate.
6. **API-6:** Preserve presence: absent optional booleans are not stated false.
7. **API-7:** Required annotations need an explicit runtime validator; Buf lint is not request validation.
8. **API-8:** Preserve complete operation metadata, including `digest_hash` for prehashed signatures.
9. **API-9:** Algorithm security and provider assurance are different claims; preserve disabled=false defaults.
10. **API-10:** Publish from the owning source workflow, then update consumer dependencies.
11. **API-11:** Review lockfile and generator changes explicitly; do not silently refresh dependencies.
12. **API-12:** Keep request-cost bounds and negative catalog/validation tests; do not weaken checks to pass.
13. **API-13:** Distinguish `caas.crypto.v1`, repository tags and artifact `api_version`.
14. **R1.10:** Source repositories do not stage generated output or graph artifacts.
15. **R5.5:** Never log secret bytes, credentials or PINs; provider configuration uses secret references.

Additional shared rules and exact enforcement are in [RULES.md](./RULES.md).

## References

- [Architecture and Boundary mapping](./references/architecture.md)
- [Full rule catalog with evidence](./references/rules.md)
- [Public contracts, generation and versions](./references/contracts.md)
- [CI, local checks and observed results](./references/checks.md)
- [Security and audit boundaries](./references/security.md)
- [Findings and doc/code disagreements](./references/findings.md)

