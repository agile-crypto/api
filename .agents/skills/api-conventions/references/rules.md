# API rule catalog

`lint/CI` means a current publication check. Runtime tests belong to the consumer
repo named in the evidence; they are not an api publication gate.
Open problems on main are in findings, not repaired here.

## Layering and ownership

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| API-1 | Keep `caas.crypto.v1` across first-party API protos, with directory-specific `citius-api-go` Go paths. Source-relative generation puts the barrel at `gen/go/api.pb.go`, not `gen/go/api/api.pb.go`. | `api/proto/api.proto`; `api/proto/types/common.proto`; `api/proto/messages/encryption.proto`; `api/proto/services/discovery_service.proto`; `citius-api-go/gen/go/api.pb.go` | lint/CI; import-path review |
| R1.6 | Put proto/domain conversion in core; generated modules contain transport data and stubs, not conversion business logic. | `citius-plans/GOLDEN_RULES.md`; `citius-core/scope_specification.go` (`ScopeSpecificationFromProto`); `citius-core/service/key/key_metadata.go` (`Metadata.ToProto`) | review |
| R1.10 | Source repositories stage sources/configuration, not `gen/` or graph artifacts. Workflow-generated binding repos necessarily commit their `gen/` tree; that is a scoped exception. | `citius-plans/GOLDEN_RULES.md`; `api/.gitignore`; `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["Assemble citius-api-go module tree"].run`, `publish.steps["Open PR against citius-api-go"].run`) | review; api gitignore |

## Contracts, naming and presence

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| API-2 | Retain published field numbers, names, oneof membership and enum values; never close gaps by renumbering. Reserve removed numbers AND names. FILE compatibility may still reject reserved removals. | `api/proto/buf.yaml` (`breaking.use`); `api/proto/messages/signing.proto` (`DigestSignRequest`, `DigestVerifyRequest`) | explicit Buf breaking/review; not publication CI |
| API-3 | Types/services/RPCs are PascalCase; fields/oneofs are lower_snake_case; enum values are UPPER_SNAKE_CASE, prefixed and start with zero unspecified. Do not enable aliases; preserve documented value ranges. | `api/proto/buf.yaml` (`lint.use`); `api/proto/types/algorithm_params.proto` (`HashAlgorithm`); `api/proto/types/common.proto` (`CryptoOperation`) | BASIC lint/CI for case, zero and aliases; prefix/range review |
| API-4 | A scope groups the same caller input shape. Create/transform scope and optional template are independent; core requires policy plus a concrete scope and checks an explicit template against scope/policy. | `api/proto/types/common.proto` (`ScopeSpecification`); `api/proto/messages/key_management.proto` (`CreateKeyRequest`); `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.CreateKey`) | consumer validation/tests; review |
| API-5 | AlgorithmDetails is typed algorithm truth; operation messages carry caller-specific AAD/context/tweak/KDF inputs; ProviderOutput carries provider-generated parameters/encoding. Vendor maps are escape hatches, not the default model. | `api/proto/types/templates.proto` (`AlgorithmDetails`); `api/proto/types/operation_params.proto` (`AeadEncryptParams`, `XtsEncryptParams`); `api/proto/messages/metadata.proto` (`ProviderOutput`) | review; partial consumer tests |
| API-6 | Preserve optional scalar and message/oneof presence. Unknown properties remain unset, not manufactured false claims. Scope security is required intent in requests and provided capability in templates. | `api/proto/types/common.proto` (`UniversalSecurityProperties`); `api/proto/types/implementation.proto` (`ImplementationProperties.constant_time`) | review; consumer presence tests |
| API-8 | Return/store/replay complete metadata. Keep `digest_hash=5`; DigestVerify takes the hash from metadata, not a separate argument. Never treat user_context as authenticated identity. | `api/proto/messages/metadata.proto` (`OperationMetadata.key_version`, `OperationMetadata.digest_hash`, `OperationMetadata`); `api/proto/messages/signing.proto` (`DigestVerifyRequest`) | review; consumer tests |
| API-13 | Wire package `v1`, source/binding tags and artifact `api_version` have different meanings. Artifact versions are major.minor; empty means initial 1.0. Release templates validate generated/v branches before tagging. | `api/proto/api.proto`; `api/proto/messages/metadata.proto` (`OperationMetadata`); `api/scripts/templates/tag-citius-api-go-release.yml` (`jobs.tag.if`, `tag.steps["Tag merged release"].run`) | CI template; review |

## Validation and tests

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| API-7 | Use explicit required oneof/field, concrete-enum and CEL constraints; generation only embeds them. Runtime callers must invoke Protovalidate. Tightening constraints can reject existing clients even when FILE breaking passes. | `api/proto/messages/encryption.proto` (`EncryptRequest`); `api/proto/types/common.proto` (`SignatureScopeSpec`); `api/proto/types/templates.proto` (`TemplateInfo`); `citius-core/template/loader.go` (`LoadStandardCatalog`); `citius-server/internal/provider/software/reqvalidate.go` (`validateRequest`) | explicit runtime validation; review; not Buf lint behavior validation |
| API-12 | Retain request-cost bounds and independent negative catalog checks. Prehashed scope lists must be supported, unique and strong enough; test failures are not permission to weaken the contract. | `api/proto/messages/digest.proto` (`XofRequest`); `api/proto/messages/policy.proto` (`BatchEvaluatePolicyRequest.evaluations`); `api/scripts/validate_standard_algorithms.py` (`validate_accepted_digest_hashes`); `api/scripts/test_validate_standard_algorithms.py` (`StandardAlgorithmCatalogTest.test_rejects_digest_hash_weaker_than_scope`); `citius-plans/GOLDEN_RULES.md` | local tests/review; catalog tests absent from publication CI |
| R3.2 | Trace an added field through its consumer; it must be consumed or explicitly rejected. Never claim an unsupported contract is implemented because stubs compile. | `citius-plans/GOLDEN_RULES.md`; `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`rejectUnconsumedCreateFields`) | review |
| R4.4 | A new check needs a negative control that demonstrably fails, followed by exact restoration. | `citius-plans/GOLDEN_RULES.md`; `api/scripts/test_validate_standard_algorithms.py` (`StandardAlgorithmCatalogTest.test_rejects_wrong_family_for_every_algorithm_kind`) | review; negative catalog cases are tests |
| R4.5 | Never loosen existing tests to go green. Changed expectations require a traced behavior change; agents do not edit conformance cases. | `citius-plans/GOLDEN_RULES.md` | review here; no api test-assertion hook |

## Security and errors

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| API-9 | Separate algorithm guarantees from provider assurance. Preserve tri-state requirements and default-enabled `disabled=false`; do not equate FIPS algorithm approval with module certification. | `api/proto/types/implementation.proto` (`ProviderRequirements`, `ProviderTemplateSupport.disabled`); `api/proto/services/provider_service.proto` (`MatchProvidersRequest.include_disabled`) | review; consumer matching tests |
| R5.5 | Never log key bytes, PINs or credentials. Use provider-instance secret references, not per-operation credentials; the server rejects CreateKey's ad-hoc provider_configuration. This also applies to message dumps/String methods. | `citius-plans/GOLDEN_RULES.md`; `api/proto/types/implementation.proto` (`ProviderInstance`); `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`rejectUnconsumedCreateFields`); `citius-provider-go/gen/provider/key_management.pb.go` (`GenerateKeyResponse.KeyMaterial`) | review; no generated redaction mechanism |
| API-8 | Keep schema error classification distinct from actual transport behavior. CryptoErrorCode documents ErrorInfo details; live ToStatusError presently returns code plus outer message without details. | `api/proto/types/common.proto` (`CryptoErrorCode`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`) | review; consumer transport tests |

R5.1 is the default operation-response boundary, not a claim that explicit
ImportKey/ExportKey contain no material. Their public fields are intentional
exceptions: `api/proto/messages/key_management.proto` (`ExportKeyRequest`, `ImportKeyRequest`).
R5.2's `Extractable` is the current public field (`KeyMetadata.extractable`, `KeyState.extractable`);
plaintext transfer requires it: `api/proto/messages/key_management.proto` (`KeyMetadata`, `KeyState`); `citius-core/service/key/transfer_plan.go` (`sourceFeasibility`).

## Generation, supply chain and commits

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| API-10 | Public bindings publish from api main/v* or manual dispatch; provider bindings publish from server provider-v* or dispatch. Generated updates are reviewed in destination PRs except Python's documented first-main bootstrap. | `api/.github/workflows/publish-citius-api-go.yml` (`on.push`); `api/.github/workflows/publish-citius-api-python.yml` (`on.push`, `publish.steps["Publish generated repository"].run`); `citius-server/.github/workflows/publish-citius-provider-go.yml` (`on.push.tags`) | CI; source/consumer review |
| API-11 | Preserve locked schema dependency commits/digests; explicitly review changes to plugin versions and lockfile. Do not run the dependency-updating wrapper as if it were the CI generator command. | `api/proto/buf.lock`; `api/proto/buf.gen.yaml` (`plugins["buf.build/protocolbuffers/go"]`); `api/proto/build_proto.sh` | review; plugins currently only partly pinned |
| R6.1 | Explain why in comments; do not introduce plan/ticket IDs or phase/next-commit notes into code. Existing historic annotations are findings, not a template. | `citius-plans/GOLDEN_RULES.md`; `api/proto/types/algorithm_params.proto` | review here; no api diff hook |
| R6.6 | Stage explicit paths; never bypass hooks/amend; push only when requested. This repo has publication checks rather than make ci. | `citius-plans/GOLDEN_RULES.md`; `api/.github/workflows/publish-citius-api-go.yml` (`jobs.publish.steps["buf lint"]`) | review; no api pre-push CI hook |