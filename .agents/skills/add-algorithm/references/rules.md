# Algorithm workflow rules

Evidence paths are workspace-relative. Core/server lint settings do not apply automatically to ossl-go.

## Layering and source ownership

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| ALG-1 | Use api/proto for public typed schema, server internal/provider for implementations and ossl-go for C FFI. Do not write algorithms in generated repos. | `api/proto/types/templates.proto:45`; `citius-server/internal/provider/software/provider.go:89`; `ossl-go/README.md:6`; `citius-server/.github/workflows/publish-citius-provider-go.yml:3` | review |
| R1.1 | Core imports no server/ossl-go/adapter code. | `citius-plans/GOLDEN_RULES.md:16`; `citius-core/.golangci.yml:134` | lint |
| R1.3 | Preserve sibling-domain fences; service/internal/app owns cross-context orchestration/checks. | `citius-plans/GOLDEN_RULES.md:18`; `citius-server/internal/app/validate.go:30` | lint |
| R1.5 | Do not implement algorithms or call concrete providers in gRPC handlers. | `citius-plans/GOLDEN_RULES.md:20`; `citius-server/.golangci.yml:36` | lint |

## Contracts and validation

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| ALG-2 | Reuse a typed AlgorithmDetails arm; keep stable template ID/map key, typed configuration, scopes/operations/status/security coherent. Reconcile catalog sources/output before merging. | `api/proto/types/templates.proto:63`; `api/proto/types/templates.proto:267`; `citius-core/template/loader.go:61`; `citius-server/proto/standard_algorithms/merge_catalog.sh:39` | test (partial); review |
| ALG-3 | Prehashed templates declare acceptedDigestHashes. Retained key material requires declared material family and supported typed shape. | `citius-core/template/digest_hashes.go:34`; `citius-core/template/key_material_compatibility.go:22`; `api/proto/types/templates.proto:341` | test; review |
| ALG-4 | Implement all template operations; validate request constraints, key encoding/type, outputs and inverse-operation metadata. Verification rejection is false,nil, not an accepted signature or a library fault. | `citius-core/provider/capability.go:93`; `citius-server/internal/provider/openssl/reqvalidate.go:42`; `citius-server/internal/provider/openssl/encoding.go:55`; `citius-server/internal/provider/openssl/sign.go:74` | test; review |
| ALG-6 | Advertise exact template IDs only after full required operations are tested. Filter OpenSSL IDs by Context, not a static shared list. | `citius-server/internal/provider/software/provider.go:28`; `citius-server/internal/provider/openssl/capability.go:106`; `citius-server/docs/OPENSSL_PROVIDER_IMPLEMENTATION_PLAN.md:325`; `citius-server/internal/app/validate.go:30` | test; review |
| ALG-9 | A new data row within an existing schema does not require generated API changes. Schema changes must preserve wire values/stored IDs and be published from the owning proto repository. | `api/proto/types/templates.proto:63`; `citius-core/service/key_orchestrator_impl.go:442`; `api/.github/workflows/publish-citius-api-go.yml:44`; `citius-server/.github/workflows/publish-citius-provider-go.yml:46` | review |
| R1.10 | Do not hand-edit/stage gen or graphify-out as feature source. | `citius-plans/GOLDEN_RULES.md:25` | review |

## Errors and API style

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| R2.1 | Use core structured errors at core/server provider boundaries; leave ossl's independent Error/sentinels as its public contract. | `citius-plans/GOLDEN_RULES.md:31`; `citius-server/internal/provider/openssl/provider.go:139`; `ossl-go/ossl/errors_common.go:20` | lint (core/server); review |
| R2.2 | Provider methods declare an errors.Op and wrap failures under that operation. | `citius-plans/GOLDEN_RULES.md:32`; `citius-server/internal/provider/openssl/provider.go:139` | review |
| R2.3 | Assert domain error codes/sentinels with helpers/errors.Is/As, not message text. | `citius-plans/GOLDEN_RULES.md:33`; `citius-server/internal/provider/openssl/sign.go:78`; `ossl-go/ossl/errors_test.go:16` | lint (partial); test; review |
| ALG-5 | Preserve cgo/!cgo parity, explicit ownership, Context-scoped operations and message/raw-digest distinction; provider work uses SealErr. | `ossl-go/ossl/doc.go:8`; `ossl-go/Makefile:46`; `ossl-go/ossl/sign_digest.go:73`; `ossl-go/ossl/cipher.go:211` | CI; test; review |

## Policy and security

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| ALG-7 | Do not widen policy permissions as an algorithm side effect. Policy-backed templates/operations require explicit allowlists; absent lists deny. | `citius-core/policy/simple_evaluator.go:58`; `citius-core/policy/simple_evaluator.go:101`; `citius-server/test/smoke/crypto/crypto_smoke_test.go:116` | test; review |
| ALG-10 | Separate algorithm properties from provider guarantees. Do not infer FIPS validation, approved generation, constant-time or zeroization from algorithm availability, mode name or self-round-trip. | `api/proto/types/templates.proto:245`; `citius-core/provider/backend.go:146`; `citius-server/internal/provider/openssl/capability.go:191`; `ossl-go/ossl/ossl.go:67` | review |
| R5.5 | Never log private key bytes, PINs/credentials or complete secret-bearing URIs/errors. | `citius-plans/GOLDEN_RULES.md:70`; `ossl-go/ossl/store.go:89` | review |

## Tests, style and commits

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| ALG-8 | Prove independent crypto behavior, malformed-input rejection, output/discovery/creation and both directions of claimed transfers. Include the actual changed backend in coverage. | `citius-server/internal/provider/software/provider_test.go:170`; `citius-server/internal/provider/contract_test.go:27`; `citius-server/test/smoke/crypto/discovery_smoke_test.go:15`; `ossl-go/ossl/sign_digest_test.go:17` | test; review |
| R4.5 | Do not weaken existing assertions or edit conformance for green tests. | `citius-plans/GOLDEN_RULES.md:58` | review |
| R4.6 | Crypto changes require official vectors or independent interop, not only self-round-trips. | `citius-plans/GOLDEN_RULES.md:59`; `ossl-go/ossl/digest_test.go:12` | test; review |
| R6.1 | Explain why; no plan/ticket IDs or phase/next-commit narration in added code comments. | `citius-plans/GOLDEN_RULES.md:76` | hook/lint (core/server); review (ossl) |
| R6.5 | Document exported APIs, use snake_case filenames/lowercase aliases and configured formatting. | `citius-plans/GOLDEN_RULES.md:80`; `citius-server/.golangci.yml:99`; `ossl-go/Makefile:80` | lint (partial); review |
| R6.6 | Run changed-repo gates, keep commits scoped/stage explicit paths and never bypass verification, amend or push without authorization. Report blocked baseline gates. | `citius-plans/GOLDEN_RULES.md:81`; `citius-core/Makefile:52`; `citius-server/Makefile:92`; `ossl-go/Makefile:86` | CI; review |

No rule requires automatic SDK regeneration, new policy defaults, a new core algorithm enum, a new provider registration, or rewriting all providers for every template variant.