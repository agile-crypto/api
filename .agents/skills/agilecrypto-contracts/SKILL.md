---
name: agilecrypto-contracts
description: "Use before planning, changing or reviewing a Citius interface that crosses repositories: public, provider or storage protobufs, generated bindings, SDK and C consumers, gRPC error mapping and golden rules R1–R6."
---
# Agilecrypto contracts

## Scope and authority

This skill owns cross-repository contract review, not a generator or a feature pipeline.
Apply it to `api`, `citius-api-go`, `citius-provider-go`, `citius-core`, `citius-server`,
`citius-go-sdk`, `citius-python-sdk`, `citius-c-api`, `citius-ui`, `ossl-go` and `citius-plans`.
For `ossl-go`, review the adapter-facing behavior; it does not own Citius wire schemas.
For `citius-plans`, this skill only describes per-change contract declarations.

Evidence describes each repository's default branch; feature branches and local checkouts are not evidence.
Public source is `api/proto/`, package `caas.crypto.v1`.
Provider source is server-owned `caas.provider.v1`; canonical storage is core-owned `caas.storage.v1`.
Current code/config wins over old design examples. Record disagreements, do not silently normalize them.
Every evidence path below is relative to the Citius workspace root.

## Contract ownership map

| Path | Owns | May depend on |
|---|---|---|
| `api/proto/{types,messages,services}/` | Public wire names, fields, presence and RPCs | Public messages, well-known types, annotations |
| `api/proto/buf*.yaml` | Lint, FILE breaking policy and public generators | Locked schema dependencies and plugins |
| `citius-server/proto/server/provider/` | Provider identity, lifecycle and primitive protocol | Shared public types/messages through source-only API copies |
| `citius-server/proto/server/store/` | Older duplicate storage schema, not provider publication | Public vocabulary; do not treat it as canonical core storage |
| `citius-core/proto/store/` → `citius-core/store/` | Persisted records and domain wrappers | Public vocabulary and protobuf runtime |
| `citius-api-go/gen/go/` | Generated public Go types, clients and gateways | Protobuf/gRPC/validation runtimes, not implementations |
| `citius-provider-go/gen/provider/` | Generated provider Go contract | The same public API types/messages |
| `citius-core/{errors,service,provider}/` | Domain codes, conversions, orchestration and backend ports | Vocabulary and generated contracts, not adapters |
| `citius-server/internal/grpc/`, `internal/provider/`, `vault-storage/` | Transport mapping and concrete adapters | Narrow core ports and published contracts |
| `citius-go-sdk/client/` | Remote gRPC wrappers | Published public Go bindings only |
| `citius-server/embed/` | Public in-process handler boundary for embedding Go programs | Server wiring; public generated service types |
| `citius-python-sdk/src/`, `citius-ui/src/` | Async clients and session-bound UI consumers | Separate `citius-api-python` distribution, then Python SDK |
| `citius-c-api/include/agc/`, `conformance/` | Header-only C contract checked against a pinned descriptor; implemented elsewhere (citius-rust) | Its descriptor pin, manifest and divergence register |
| `citius-plans/changes/<id>/` | Declared before/after contracts and affected flows | Recorded impact analysis; not runtime enforcement |

## Before you change code

1. Read `citius-plans/GOLDEN_RULES.md`, especially §7; retain its R1–R6 IDs.
2. Identify the source owner, wire package, generated destination, persisted data and every consumer.
3. Navigate the existing graph, then verify source locations with `sed -n` or `grep -n`.
4. Read the changed proto, its imports, generated descriptors and actual SDK/handler conversion.
5. Compare against a recorded supported baseline; local `main` is a review baseline, not release proof.
6. Classify wire, Go/Python source, C ABI and stored-data compatibility separately.
7. Preserve field/enum numbers, reserved names/numbers, oneof membership and optional presence.
8. Trace each accepted field to enforcement or explicit rejection, including embedded entrypoints.
9. Trace domain errors through `errors.GRPCCode` and `grpcstatus.ToStatusError` to SDK/UI handling.
10. Check metadata replay, provider output, policy/authz, opaque material and extractability semantics.
11. Name the binding releases and consumer dependency updates; inspect sibling `replace`/editable paths.
12. Declare changed symbols, signatures, errors and breaking status in the change's Contract table.
13. Use `impact.json` and `flows/<Service>.<Rpc>.after.archify.md` to declare reached RPCs and changed arrows.
14. Record checks as passed, failed, skipped or unconfirmed; never infer enforcement from a comment.

## Most important rules

1. **AC-1:** Preserve source ownership, wire namespace and real published module/import paths.
2. **AC-2:** Never reuse or renumber published fields/enum values; reserve removals and check FILE compatibility.
3. **AC-3 / R1.10:** Regenerate from owning sources; review provenance and release consumers together.
4. **AC-4 / R1:** Keep core adapter-free, siblings isolated, handlers thin and conversions in core.
5. **AC-5 / R2.1–R2.3:** Return structured domain errors with typed Code/Op; do not compare error strings.
6. **AC-6 / R2.4:** Handlers must not call gRPC `status.Error`, `Errorf`, `New` or `Newf` directly.
7. **AC-7 / R2.5–R2.6:** A1 exposes only the outer domain message; A2 returns sanitized Internal.
8. **AC-8 / R3:** Authorize, reject unsupported fields, convert and revalidate; annotations are not validators.
9. **AC-9 / R2.7:** Reject missing provider output and unknown policy fields; absent assurance meets no requirement.
10. **AC-10:** Preserve typed intent, presence and complete operation metadata across supported consumers/modes.
11. **AC-11:** C conformance proves its declared snapshot only; protect the descriptor, manifest and ABI contract.
12. **AC-12 / R4:** Keep exact negative status assertions and independent crypto checks; never weaken conformance cases.
13. **AC-13 / R5:** Keep material opaque, policy in core, authz explicit and retained-material custody restrictive.
14. **AC-14 / R6, R2.8:** No shipping panic stubs, process-ID comments or hook bypass; stage explicit paths.
15. **AC-15:** Declare per-change contracts and flow impact; evidence/plan checks do not replace runtime tests.

Read [RULES.md](./RULES.md) for the self-contained enforcement column.
GOLDEN_RULES §7 lists mechanical checks (depguard `grpc-handlers-thin`, `core-no-adapters`, forbidigo on
gRPC `status` and `panic`, `golden_rules_diff.py`, pre-commit hooks) that the core and server `.golangci.yml`
files on `main` do not carry. Treat those rules as review until the config has them.

## Before you commit or approve

Commands below come from each repository's CI workflow, Makefile or README on `main`. Run from the stated directory.
Generation, build, installation and full CI can write state; do not run them during a read-only audit.

| Directory | Gate / local command | Limit |
|---|---|---|
| `api/proto/` | `buf lint`; `buf build` | Publish workflows run `buf lint`; neither tests compatibility |
| `api/proto/` | `buf breaking --against '../.git#ref=main,subdir=proto'` | Local review check; no workflow runs it |
| `citius-server/proto/` | `buf lint --path server/provider`; `buf build --path server/provider` | Source checks, not generated-snapshot parity |
| `citius-server/proto/` | `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` | Local review check; not a CI gate |
| `citius-core/proto/` | `buf lint`; `buf breaking --against '../.git#ref=main,subdir=proto' --path store` | Local only; core CI runs no buf step |
| `citius-core/` | `go build ./...`; `go vet ./...`; `go test ./... -race -count=1`; `golangci-lint run` | Steps of `citius-core/.github/workflows/ci.yml`; core has no Makefile |
| `citius-server/` | `make proto`; `make ci OPENSSL_PREFIX=<OpenSSL 3.5+ install>` | CI job `ci`: lint-go, buf lint, race tests, smoke; `make help` lists targets |
| `citius-go-sdk/` | `golangci-lint run ./client/...`; `go test ./client/... -race -count=1` | Workflow `merge-gate`; Makefile has no `ci` target |
| `citius-python-sdk/` | `ruff check .`; `pytest`; `python -m build` | CI job `test` over its Python matrix; no mypy gate |
| `citius-ui/` | `uv run ruff format --check src tests`; `uv run ruff check src tests`; `uv run mypy`; `uv run pytest -q` | CI job `quality`; needs the `citius-python-sdk` submodule |
| `citius-c-api/` | `cmake -S . -B build`; `cmake --build build`; `ctest --test-dir build --output-on-failure` | Header-only; conformance needs Python protobuf and pyyaml; ABI check skips without abidw or `AGC_ABI_LIB` |

The golangci-lint version is pinned in each repository's workflow; read it there, do not restate it.

The public/provider publication jobs lint, generate and build assembled bindings, not all consumers.
Do not hand-edit generated output. Generated-only destination trees and canonical core `store/`
are scoped generation exceptions; `graphify-out/` is never a contract artifact to commit.
Run changed consumer tests and name skips; a green generated build is not interop or security proof.

## Use sibling skills, do not duplicate them

- [api-conventions](../api-conventions/SKILL.md): public schema conventions and source-specific checks.
- [citius-proto-sync](../citius-proto-sync/SKILL.md): exact generation, publication and update procedure.
- [intent-api-design](../intent-api-design/SKILL.md): typed scopes, templates, properties and metadata semantics.
- [citius-boundary-pattern](https://github.com/agile-crypto/citius-core/blob/HEAD/.agents/skills/citius-boundary-pattern/SKILL.md): detailed ports, factories and layering.
- the `citius-security-review` skill (kept private; factory agents have it): detailed security review and disclosure.
- [citius-provider-go-conventions](https://github.com/agile-crypto/citius-provider-go/blob/HEAD/.agents/skills/citius-provider-go-conventions/SKILL.md): provider binding specifics.
- [citius-api-go-conventions](https://github.com/agile-crypto/citius-api-go/blob/HEAD/.agents/skills/citius-api-go-conventions/SKILL.md): public binding specifics.

## References

- [Architecture and ownership](./references/architecture.md).
- [Full rules and R1–R6 crosswalk](./references/rules.md).
- [Wire, errors, consumers and per-change contracts](./references/contracts.md).
- [Configured checks, §7 limits and observed results](./references/checks.md).
- [Security-sensitive contract boundaries](./references/security.md).
- [Findings and verification limits](./references/findings.md).

## Where the contracts are not enforced yet

- FILE breaking is configured in each `proto/buf.yaml` but no workflow or Makefile runs it: `api/proto/buf.yaml` (`breaking`); `citius-server/Makefile` (target `lint-proto`).
- GOLDEN_RULES §7 checks are absent from `main` configs: `citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks); `citius-core/.golangci.yml` (`depguard`); `citius-server/.golangci.yml` (`depguard`).
- SDKs still send `provider_configuration`, which the server rejects: `citius-go-sdk/client/keymanagement/requests.go` (`WithProviderConfiguration`); `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`rejectUnconsumedCreateFields`).
- Detailed CryptoErrorCode documentation exceeds the A1 mapper: `api/proto/types/common.proto` (`CryptoErrorCode`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`).
- C conformance proves its pinned descriptor only; compare the pin with api `main` before claiming parity: `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md`.
