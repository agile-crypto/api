---
name: agilecrypto-contracts
description: "Use before planning, changing or reviewing a Citius interface across repositories: public/provider/storage protobuf compatibility, generated bindings, SDK and C ABI consumers, gRPC errors, conformance and golden rules R1–R6. Declare the affected contracts and distinguish real checks from review-only obligations."
---
# Agilecrypto contracts

## Scope and authority

This skill owns cross-repository contract review, not a generator or a feature pipeline.
Apply it to `api`, `citius-api-go`, `citius-provider-go`, `citius-core`, `citius-server`,
`citius-go-sdk`, `citius-python-sdk`, `citius-c-api`, `citius-ui`, `ossl-go` and `citius-plans`.
For `ossl-go`, review the adapter-facing behavior; it does not own Citius wire schemas.
For `citius-plans`, this skill only describes per-change contract declarations.

Catalog revision is `api@60aa503`.
Evidence describes the current working trees, including unreleased changes, not just HEAD.
Public source is `api/proto/`, package `caas.crypto.v1`; it currently has 98 RPCs.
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
| `citius-go-sdk/client/`, separate `embedded/` module | Remote wrappers and opt-in in-process transport | Published API; server dependency only in embedded mode |
| `citius-python-sdk/src/`, `citius-ui/src/` | Async clients and session-bound UI consumers | Separate `citius-api-python` distribution, then Python SDK |
| `citius-c-api/include/agc/`, `conformance/` | Independent C ABI and pinned-snapshot projection | Its descriptor pin, manifest and divergence register |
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
10. Check metadata replay, provider output, policy/authz, opaque material and exportability semantics.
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
The R5.2 `Extractable` default wording is stale: current code uses exportability and inferred provenance.
Do not restate the old default as implemented; preserve non-escalation and report the gap.

## Before you commit or approve

Commands below are found in config or were confirmed locally. Run from the stated directory.
Generation, build, installation and full CI can write state; do not run them during a read-only audit.

| Directory | Gate / local command | Limit |
|---|---|---|
| `api/proto/` | `buf lint`; `buf build` | Lint/build passed; neither tests compatibility |
| `api/proto/` | `buf breaking --against '../.git#ref=main,subdir=proto'` | Local review check; six current diagnostics; absent from publication CI |
| `citius-server/proto/` | `buf lint --path server/provider`; `buf build --path server/provider` | Source checks, not generated-snapshot parity |
| `citius-server/proto/` | `buf breaking --against '../.git#ref=main,subdir=proto' --path server/provider` | Passed locally; not a CI gate |
| `citius-core/proto/` | `buf lint`; `buf breaking --against '../.git#ref=main,subdir=proto' --path store` | Lint passed; one storage breaking diagnostic |
| `citius-core/`, `citius-server/` | `make ci BASE=origin/main` | Configured CI jobs `ci`; server also runs smoke; full gate results unconfirmed |
| `citius-go-sdk/` | `make ci` | Existing Makefile target, no tracked lint config/CI; client-only, not embedded |
| `citius-python-sdk/` | `ruff check .`; `pytest`; `python -m build` | CI job `test`, Python 3.10/3.12; no mypy gate |
| `citius-ui/` | `uv run ruff format --check src tests`; `uv run ruff check src tests`; `uv run mypy`; `uv run pytest -q` | CI job `quality`; selected mypy scope and sibling SDK source |
| `citius-c-api/` | `ctest --test-dir build --output-on-failure` | Documented build required; Python registration conditional; ABI check can exit 0 without checking |

The public/provider publication jobs lint, generate and build assembled bindings, not all consumers.
Do not hand-edit generated output. Generated-only destination trees and canonical core `store/`
are scoped generation exceptions; `graphify-out/` is never a contract artifact to commit.
Run changed consumer tests and name skips; a green generated build is not interop or security proof.

## Use sibling skills, do not duplicate them

- [api-conventions](../api-conventions/SKILL.md): public schema conventions and source-specific checks.
- [citius-proto-sync](../citius-proto-sync/SKILL.md): exact generation, publication and update procedure.
- [intent-api-design](../intent-api-design/SKILL.md): typed scopes, templates, properties and metadata semantics.
- [citius-boundary-pattern](../citius-boundary-pattern/SKILL.md): detailed ports, factories and layering.
- [citius-security-review](../citius-security-review/SKILL.md): detailed security review and disclosure.
- [citius-provider-go-conventions](../citius-provider-go-conventions/SKILL.md): provider binding specifics.
- [citius-api-go-conventions](../citius-api-go-conventions/SKILL.md): public binding specifics.

## References

- [Architecture and ownership](./references/architecture.md).
- [Full rules and R1–R6 crosswalk](./references/rules.md).
- [Wire, errors, consumers and per-change contracts](./references/contracts.md).
- [Configured checks, §7 limits and observed results](./references/checks.md).
- [Security-sensitive contract boundaries](./references/security.md).
- [Findings and verification limits](./references/findings.md).

## Where the contracts are not enforced yet

- FILE breaking is configured but omitted from the gates: `api/.github/workflows/publish-citius-api-go.yml:39`; `citius-core/Makefile:94`.
- Provider generated context/constraints exceed source: `citius-provider-go/gen/provider/key_management.pb.go:46`.
- Consumers still use removed provider configuration: `citius-go-sdk/client/keymanagement/requests.go:142`.
- Detailed CryptoErrorCode documentation exceeds the A1 mapper: `api/proto/types/common.proto:797`; `citius-server/internal/grpc/status/status.go:47`.
- C conformance targets 90 pinned RPCs, not current API parity: `citius-c-api/conformance/tier1b_surface.py:38`.
