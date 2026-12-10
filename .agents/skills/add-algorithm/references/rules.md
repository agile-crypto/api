# Algorithm workflow rules

Evidence paths are workspace-relative. Core/server lint settings do not apply automatically to ossl-go.

## Layering and source ownership

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| ALG-1 | Use api/proto for public typed schema, server internal/provider for implementations and ossl-go for C FFI. Do not write algorithms in generated repos. | `api/proto/types/templates.proto` (`AlgorithmDetails`); `citius-server/internal/provider/software/provider.go` (`Provider.GenerateKey`); `ossl-go/README.md` (§ ossl-go); `citius-server/.github/workflows/publish-citius-provider-go.yml` (`name`) | review |
| R1.1 | Core imports no server/ossl-go/adapter code. | `citius-plans/GOLDEN_RULES.md` (§ 1. Layering (DDD)); `citius-core/go.mod` | review (no adapter depguard rule in `citius-core/.golangci.yml`) |
| R1.3 | Preserve sibling-domain fences; service/internal/app owns cross-context orchestration/checks. | `citius-plans/GOLDEN_RULES.md` (§ 1. Layering (DDD)); `citius-core/.golangci.yml` (`template-no-siblings`, `provider-no-siblings`); `citius-server/internal/app/validate.go` (`ValidateProviderCapabilities`) | lint (core depguard) |
| R1.5 | Do not implement algorithms or call concrete providers in gRPC handlers. | `citius-plans/GOLDEN_RULES.md` (§ 1. Layering (DDD)) | review (no handler depguard rule in `citius-server/.golangci.yml`) |

## Contracts and validation

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| ALG-2 | Reuse a typed AlgorithmDetails arm; keep stable template ID/map key, typed configuration, scopes/operations/status/security coherent. Keep catalog copies identical; reconcile category files before merging. | `api/proto/types/templates.proto` (`AlgorithmDetails`, `TemplateInfo`); `citius-core/template/loader.go` (`LoadStandardCatalog`); `api/scripts/validate_standard_algorithms.py` (`main`); `citius-server/proto/standard_algorithms/merge_catalog.sh` | test (partial); local catalog validator; review |
| ALG-3 | Prehashed templates declare acceptedDigestHashes. Retained key material requires declared material family and supported typed shape. | `citius-core/template/digest_hashes.go` (`ValidateAcceptedDigestHashes`); `citius-core/template/key_material_compatibility.go` (`KeyMaterialProfileFor`); `api/proto/types/templates.proto` (`TemplateInfo.key_material_family`) | test; review |
| ALG-4 | Implement all template operations; validate request constraints, key encoding/type, outputs and inverse-operation metadata. Verification rejection is false,nil, not an accepted signature or a library fault. | `citius-core/provider/capability.go` (`RequiredCapabilities`); `citius-server/internal/provider/openssl/reqvalidate.go` (`validateRequest`); `citius-server/internal/provider/openssl/encoding.go` (`generatedKey`); `citius-server/internal/provider/openssl/sign.go` (`verifyOutcome`) | test; review |
| ALG-6 | Advertise exact template IDs only after full required operations are tested. Filter OpenSSL IDs by Context, not a static shared list. | `citius-server/internal/provider/software/provider.go` (`Provider.SupportedAlgorithms`); `citius-server/internal/provider/openssl/capability.go` (`deriveAlgorithms`); `citius-server/internal/app/validate.go` (`ValidateProviderCapabilities`) | test; review |
| ALG-9 | A new data row within an existing schema does not require generated API changes. Schema changes must preserve wire values/stored IDs and be published from the owning proto repository. | `api/proto/types/templates.proto` (`AlgorithmDetails`); `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.generateAndPersistKey`); `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["buf generate"].run`); `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["buf generate"].working-directory`) | review |
| R1.10 | Do not hand-edit/stage gen or graphify-out as feature source. | `citius-plans/GOLDEN_RULES.md` | review |

## Errors and API style

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| R2.1 | Use core structured errors at core/server provider boundaries; leave ossl's independent Error/sentinels as its public contract. | `citius-plans/GOLDEN_RULES.md`; `citius-server/internal/provider/openssl/provider.go` (`Provider.GenerateKey`); `ossl-go/ossl/errors_common.go` (`Error`) | lint (core/server); review |
| R2.2 | Provider methods declare an errors.Op and wrap failures under that operation. | `citius-plans/GOLDEN_RULES.md`; `citius-server/internal/provider/openssl/provider.go` (`Provider.GenerateKey`) | review |
| R2.3 | Assert domain error codes/sentinels with helpers/errors.Is/As, not message text. | `citius-plans/GOLDEN_RULES.md`; `citius-server/internal/provider/openssl/sign.go` (`verifyOutcome`); `ossl-go/ossl/errors_test.go` (`TestNewErrorDrainsQueue`) | lint (partial); test; review |
| ALG-5 | Preserve cgo/!cgo parity, explicit ownership, Context-scoped operations and message/raw-digest distinction; provider work uses SealErr. | `ossl-go/ossl/doc.go`; `ossl-go/Makefile` (target `api-parity`); `ossl-go/ossl/sign_digest.go`; `ossl-go/ossl/cipher.go` (`AEAD.SealErr`) | CI; test; review |

## Policy and security

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| ALG-7 | Do not widen policy permissions as an algorithm side effect. Policy-backed templates/operations require explicit allowlists; absent lists deny. | `citius-core/policy/simple_evaluator.go` (`SimpleRulesEvaluator.AllowsTemplate`, `SimpleRulesEvaluator.AllowedTemplateIDs`); `citius-server/test/smoke/crypto/crypto_smoke_test.go` (`seedPolicy`) | test; review |
| ALG-10 | Separate algorithm properties from provider guarantees. Do not infer FIPS validation, approved generation, constant-time or zeroization from algorithm availability, mode name or self-round-trip. | `api/proto/types/templates.proto` (`ScopedCapabilities`); `citius-core/provider/backend.go`; `citius-server/internal/provider/openssl/capability.go`; `ossl-go/ossl/ossl.go` | review |
| R5.5 | Never log private key bytes, PINs/credentials or complete secret-bearing URIs/errors. | `citius-plans/GOLDEN_RULES.md`; `ossl-go/ossl/store.go` (`Context.loadKey`) | review |

## Tests, style and commits

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| ALG-8 | Prove independent crypto behavior, malformed-input rejection, output/discovery/creation and both directions of claimed transfers. Include the actual changed backend in coverage. | `citius-server/internal/provider/software/provider_test.go` (`TestProvider_SupportedAlgorithms_everyEntryMatchesCatalogAndDispatches`); `citius-server/internal/provider/contract_test.go` (`TestBackends_alwaysSetProviderOutput`); `citius-server/test/smoke/crypto/discovery_smoke_test.go`; `ossl-go/ossl/sign_digest_test.go` (`TestSignDigestNoDoubleHashEd25519`) | test; review |
| R4.5 | Do not weaken existing assertions or edit conformance for green tests. | `citius-plans/GOLDEN_RULES.md` | review |
| R4.6 | Crypto changes require official vectors or independent interop, not only self-round-trips. | `citius-plans/GOLDEN_RULES.md`; `ossl-go/ossl/digest_test.go` | test; review |
| R6.1 | Explain why; no plan/ticket IDs or phase/next-commit narration in added code comments. | `citius-plans/GOLDEN_RULES.md` (§ 6. Style and commits) | review (no comment-diff script on core/server `main`) |
| R6.5 | Document exported APIs, use snake_case filenames/lowercase aliases and configured formatting. | `citius-plans/GOLDEN_RULES.md` (§ 6. Style and commits); `citius-server/.golangci.yml` (`filename-format`, `import-alias-naming`); `ossl-go/Makefile` (target `fmt-check`) | lint (partial); review |
| R6.6 | Run changed-repo gates, keep commits scoped/stage explicit paths and never bypass verification, amend or push without authorization. Report blocked baseline gates. | `citius-plans/GOLDEN_RULES.md` (§ 6. Style and commits); `citius-core/.github/workflows/ci.yml`; `citius-server/Makefile` (target `ci`); `ossl-go/Makefile` (target `ci`) | CI; review |

No rule requires automatic SDK regeneration, new policy defaults, a new core algorithm enum, a new provider registration, or rewriting all providers for every template variant.