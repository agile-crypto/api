---
name: add-algorithm
description: Steps to add a cryptographic algorithm to Citius behind a template, with provider support, properties, tests and docs. Use when a card asks for a new algorithm or parameter set.
---
# Adding an algorithm

## Scope and verified owners

Use across `api`, `citius-core`, `citius-server` and `ossl-go`.
Do not implement providers in `citius-provider-go`: it is generated protocol code.
Do not create a new algorithm enum/registry in the core root merely to add a variant.
The public API already exposes typed algorithm configuration through TemplateInfo/discovery.
CreateKey accepts a scope plus an optional template ID; "never expose it on the API" is false.
Code and current deployed catalog win over stale plans or category files.

| Path, relative to the workspace | Owns | May depend on |
|---|---|---|
| `api/proto/types/templates.proto`, `algorithm_params.proto` | AlgorithmDetails oneof and typed parameters | API types and buf.validate |
| `api/proto/standard_algorithms.json` | Canonical merged catalogue delivered by API | Existing TemplateInfo schema |
| `citius-server/proto/standard_algorithms.json`, `citius-core/data/standard_algorithms.json` | Copies of the merged catalogue the server loads and core tests read | Must stay identical to the API copy |
| `citius-server/proto/standard_algorithms/*.json`, `merge_catalog.sh` | Category-source catalogues and their merge script | Existing schema; they lack metadata the merged copy has |
| `citius-core/template/` | Catalog loading, matching, digest constraints, retained-key shape | Core vocabulary, API types, core errors; no sibling domains |
| `citius-core/provider/` | Backend and optional primitive ports, matching/transfer properties; also `software/` and `loopback/` copies used by core tests | Core vocabulary, generated provider messages; no adapters |
| `citius-core/service/key/`, `citius-core/service/crypto/` | Cross-domain orchestration and stored provider/template routing | Core domains and provider ports |
| `citius-server/internal/provider/{software,openssl}/` | Concrete Go/CIRCL or OpenSSL operations and encodings | Core ports/errors, generated types; openssl may use ossl-go |
| `citius-server/internal/app/validate.go` | Template/provider startup consistency | Both template/provider domains |
| `citius-server/internal/cmd/server/wire.go` | Registration and configured contexts | Server adapters/application wiring |
| `ossl-go/ossl/` | libcrypto binding, named strings, capabilities, !cgo mirror | C/libcrypto and stdlib; no Citius domain/protocol imports |
| `citius-provider-go/gen/provider/`, `citius-api-go/gen/go/` | Published generated contracts | Their source .proto repositories; no handwritten crypto |

## Before you change code

1. Read [rules](./RULES.md), [architecture](./references/architecture.md) and [contracts](./references/contracts.md).
2. Trace one comparable existing algorithm from catalog to typed request, provider dispatch and tests.
3. Classify the change: new parameter set within an existing arm, new algorithm arm, new operation, or missing binding support.
4. Compare the merged catalog copies with the server's category files before any merge; `merge_catalog.sh` output is not the committed file.
5. Check local/released module versions and replace/workspace paths. Do not claim a local change is used by the server without checking resolution.

## Implementation sequence

### 1. Model only what is missing

Reuse an existing AlgorithmDetails arm if it expresses the intended configuration.
For a genuinely missing family/parameter, change `api/proto/types/templates.proto` or `algorithm_params.proto` first.
Extend typed enums/fields without changing existing wire values or stored template-ID meaning.
Audit consumers' switches and metadata mappings; a schema-valid new arm is not runtime support.
Core changes are needed only for missing scope/operation validation, capability mapping or retained-key shape.

### 2. Define the template as data

Keep map key and `templateId` identical and stable.
Set typed algorithm parameters, status, scopedCapabilities, operations and per-scope security properties.
State strength/PQ/standards properties only with evidence; securityGuarantees are informational, not matching filters.
For prehashed signature scopes, set `acceptedDigestHashes`.
For reusable retained keys, set `keyMaterialFamily` and support the typed key shape in `template/key_material_compatibility.go`.
Algorithm FIPS approval is not provider certification; keep implementation properties on the provider.
Update the API, server and core copies of `standard_algorithms.json` together and keep them byte-identical.
Run `python3 scripts/validate_standard_algorithms.py` in `api/` against the changed catalog.
Reconcile category-source metadata before running `merge_catalog.sh`; inspect the full output diff.

### 3. Implement the actual provider path

Ports are `citius-core/provider/backend.go`, not a server `internal/provider/backend.go`.
Implement in the server provider the server registers: `internal/provider/software/` or `internal/provider/openssl/`.
Core's `provider/software/` copy serves core tests; check whether it must follow.
Add all operations the template declares through the existing optional interfaces.
Validate provider requests, use core errors with an op, and reject unsupported arms/parameter combinations.
Bad signatures map to `Valid:false` without an error; malformed keys/configuration remain errors.
Honor key encodings on generate/parse, and populate ProviderOutput on successful artifact-producing responses.
Use core helpers `NoOutputUnencoded`, `NoOutput`, `AeadOutput` or `BlockCipherOutput` as appropriate.
Record fresh nonce/IV/tag/encoding data so the inverse operation can consume the same metadata.
If retained-key transfer is in scope, update provider privateKeyEncoding/TransferCapabilities and prove the encoding is accepted.

### 4. Add binding support only if required

Existing ossl-go generic EVP APIs already cover more families than the server provider implements.
Reuse the correct Context API; do not add cgo to the server.
Only add named constants, options, codecs or an in-package capability type when the existing surface is insufficient.
Keep names open to external providers; package-private Capability methods mean callers cannot implement one outside ossl.
Update `ossl/nocgo.go` for any exported API change; use explicit Close/Unload, not finalizers or a fictitious public Free.
Preserve message versus raw-digest semantics. Use `SealErr` on fallible provider paths.
Review constant-time and zeroization claims; do not claim all exposed algorithms are constant-time.

### 5. Advertise only verified support

Software has an explicit SupportedAlgorithms template-ID list.
OpenSSL filters its `capability.go` catalog through the instance Context at construction.
Add an ID only when all its required provider operations are implemented and tested.
Do not infer server support from an OpenSSL name, or approved-module status from the name `openssl-fips`.
Run `app.ValidateAllProviders` through real startup wiring and test unsupported/restricted-context negatives.
Changing an existing provider's algorithms needs no new registration; a new backend needs deliberate wiring and ordering.
Keep policies explicit: do not broaden existing allowed_templates/allowed_operations as a side effect.

### 6. Prove behavior before publishing

Add official known-answer vectors or an independent library/CLI interop check, not self-round-trips alone.
Test wrong key/curve/size, unsupported combinations, malformed input, changed message/context and tampered authentication data.
For signatures, prove raw-digest paths do not double-hash and encodings agree across peers.
Test provider output, advertised IDs and capability interfaces; the shared contract test currently omits OpenSSL.
Add a real handler smoke scenario under `citius-server/test/smoke/crypto/`, including policy-backed creation/discovery and the operation.
Prove both directions of any cross-provider transfer/interop claim. Do not weaken conformance or existing assertions.

### 7. Publish only necessary contract changes and document reality

Catalog-only changes within the existing schema do not require gRPC/SDK regeneration merely because discovery returns a new row.
Schema changes require generation/publication from the owning proto repo, then consumer dependency updates.
Provider proto changes originate in `citius-server/proto/server/provider/`, not citius-provider-go.
Generated outputs are published by the repository workflows; do not hand-edit generated bindings.
Keep implementation code, metadata, documented properties and declared limitations consistent; prose/wiki is not runtime authority.

## Before you commit

Run the gate of each changed repo, not an invented global "add algorithm" command:
- Core: the steps of `citius-core/.github/workflows/ci.yml` (`go build`, `go vet`, `go test -race`, golangci-lint); core has no Makefile.
- Server: `make proto`, then `make ci OPENSSL_PREFIX=<OpenSSL 3.5+ install>` (lint-go, buf lint, race tests, smoke).
- Binding: `OPENSSL_PREFIX=<OpenSSL 3.5+ install> ./scripts/ci.sh`, which its CI runs (`make ci`: vet, fmt-check, race, cgocheck2, nocgo, api-parity).
- API schema: `buf lint` in `api/proto`, as the publish workflows do; catalog: `validate_standard_algorithms.py`.
Exact commands and limits are in [checks](./references/checks.md); per-repo detail is in
[core checks](https://github.com/agile-crypto/citius-core/blob/HEAD/.agents/skills/citius-core-conventions/references/checks.md), [server checks](https://github.com/agile-crypto/citius-server/blob/HEAD/.agents/skills/citius-server-conventions/references/checks.md),
[ossl-go checks](https://github.com/agile-crypto/ossl-go/blob/HEAD/.agents/skills/ossl-go-conventions/references/checks.md) and [api checks](../api-conventions/references/checks.md).
For read-only review, use complete out-of-tree copies and offline Go flags; never regenerate or tidy the source repos.

## Most important rules

**ALG-1–ALG-10** cover owners, typed model/catalog coherence, retained-key compatibility, provider behavior, binding parity, truthful advertisement, explicit policy, independent tests, selective publication and evidence-backed security.
Also apply **R1.1**, **R1.3**, **R1.5**, **R1.10**, **R2.1**, **R2.3**, **R4.5**, **R4.6**, **R5.5** and **R6.6**.

## References and current gaps

- [Architecture](./references/architecture.md), [rules and evidence](./references/rules.md), [contracts](./references/contracts.md), [checks](./references/checks.md).
- Security review of a new algorithm: the `citius-security-review` skill (kept private; factory agents have it).
- FIPS flags do not prove certification or that Go-generated symmetric material originated in the module.
