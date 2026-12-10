# API rule catalog

`lint/CI` means a current publication check. Runtime tests belong to the consumer
repo named in the evidence; they are not an api publication gate.
The reviewed checkout's known failures are retained in findings, not repaired.

## Layering and ownership

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| API-1 | Keep `caas.crypto.v1` across first-party API protos, with directory-specific `citius-api-go` Go paths. Source-relative generation puts the barrel at `gen/go/api.pb.go`, not `gen/go/api/api.pb.go`. | `api/proto/api.proto:5`; `api/proto/api.proto:7`; `api/proto/types/common.proto:7`; `api/proto/messages/encryption.proto:7`; `api/proto/services/discovery_service.proto:7`; `citius-api-go/gen/go/api.pb.go:9` | lint/CI; import-path review |
| R1.6 | Put proto/domain conversion in core; generated modules contain transport data and stubs, not conversion business logic. | `citius-plans/GOLDEN_RULES.md:21`; `citius-core/scope_specification.go:164`; `citius-core/service/key_metadata.go:71` | review |
| R1.10 | Source repositories stage sources/configuration, not `gen/` or graph artifacts. Workflow-generated binding repos necessarily commit their `gen/` tree; that is a scoped exception. | `citius-plans/GOLDEN_RULES.md:25`; `api/.gitignore:1`; `api/.github/workflows/publish-citius-api-go.yml:94`; `api/.github/workflows/publish-citius-api-go.yml:124` | review; api gitignore |

## Contracts, naming and presence

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| API-2 | Retain published field numbers, names, oneof membership and enum values; never close gaps by renumbering. Reserve removed numbers AND names. FILE compatibility may still reject reserved removals. | `api/proto/buf.yaml:7`; `api/proto/messages/key_management.proto:99`; `api/proto/messages/signing.proto:115`; `citius-server/proto/server/provider/key_management.proto:35` | explicit Buf breaking/review; not publication CI |
| API-3 | Types/services/RPCs are PascalCase; fields/oneofs are lower_snake_case; enum values are UPPER_SNAKE_CASE, prefixed and start with zero unspecified. Do not enable aliases; preserve documented value ranges. | `api/proto/buf.yaml:10`; `api/proto/types/algorithm_params.proto:33`; `api/proto/types/common.proto:864`; `api/proto/types/common.proto:949` | BASIC lint/CI for case, zero and aliases; prefix/range review |
| API-4 | A scope groups the same caller input shape. Create/transform scope and optional template are independent; live core requires policy plus a concrete scope and checks an explicit template against scope/policy. | `api/proto/types/common.proto:15`; `api/proto/messages/key_management.proto:105`; `api/proto/messages/key_management.proto:109`; `citius-core/service/key_orchestrator_impl.go:144`; `citius-core/service/key_orchestrator_impl.go:148`; `citius-core/service/key_orchestrator_impl.go:171` | consumer validation/tests; review |
| API-5 | AlgorithmDetails is typed algorithm truth; operation messages carry caller-specific AAD/context/tweak/KDF inputs; ProviderOutput carries provider-generated parameters/encoding. Vendor maps are escape hatches, not the default model. | `api/proto/types/templates.proto:28`; `api/proto/types/operation_params.proto:65`; `api/proto/types/operation_params.proto:79`; `api/proto/messages/metadata.proto:276` | review; partial consumer tests |
| API-6 | Preserve optional scalar and message/oneof presence. Unknown properties remain unset, not manufactured false claims. Scope security is required intent in requests and provided capability in templates. | `api/proto/types/common.proto:259`; `api/proto/types/common.proto:267`; `api/proto/types/common.proto:247`; `api/proto/types/implementation.proto:70` | review; consumer presence tests |
| API-8 | Return/store/replay complete metadata. Keep `digest_hash=5`; DigestVerify takes the hash from metadata, not a separate argument. Never treat user_context as authenticated identity. | `api/proto/messages/metadata.proto:315`; `api/proto/messages/metadata.proto:354`; `api/proto/messages/signing.proto:112`; `api/proto/messages/signing.proto:115`; `api/proto/messages/metadata.proto:343` | review; consumer tests |
| API-13 | Wire package `v1`, source/binding tags and artifact `api_version` have different meanings. Artifact versions are major.minor; empty means initial 1.0. Release templates validate generated/v branches before tagging. | `api/proto/api.proto:5`; `api/proto/messages/metadata.proto:324`; `api/proto/messages/metadata.proto:336`; `api/scripts/templates/tag-citius-api-go-release.yml:15`; `api/scripts/templates/tag-citius-api-go-release.yml:32` | CI template; review |

## Validation and tests

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| API-7 | Use explicit required oneof/field, concrete-enum and CEL constraints; generation only embeds them. Runtime callers must invoke Protovalidate. Tightening constraints can reject existing clients even when FILE breaking passes. | `api/proto/messages/encryption.proto:25`; `api/proto/types/common.proto:286`; `api/proto/types/templates.proto:350`; `citius-core/template/loader.go:62`; `citius-server/internal/provider/software/reqvalidate.go:48` | explicit runtime validation; review; not Buf lint behavior validation |
| API-12 | Retain request-cost bounds and independent negative catalog checks. Prehashed scope lists must be supported, unique and strong enough; test failures are not permission to weaken the contract. | `api/proto/messages/digest.proto:134`; `api/proto/messages/policy.proto:271`; `api/scripts/validate_standard_algorithms.py:120`; `api/scripts/test_validate_standard_algorithms.py:112`; `citius-plans/GOLDEN_RULES.md:58` | local tests/review; catalog tests absent from publication CI |
| R3.2 | Trace an added field through its consumer; it must be consumed or explicitly rejected. Never claim an unsupported contract is implemented because stubs compile. | `citius-plans/GOLDEN_RULES.md:45`; `citius-server/internal/grpc/keymanagement/key_management_handler.go:117` | review |
| R4.4 | A new check needs a negative control that demonstrably fails, followed by exact restoration. | `citius-plans/GOLDEN_RULES.md:57`; `api/scripts/test_validate_standard_algorithms.py:50` | review; negative catalog cases are tests |
| R4.5 | Never loosen existing tests to go green. Changed expectations require a traced behavior change; agents do not edit conformance cases. | `citius-plans/GOLDEN_RULES.md:58` | review here; no api test-assertion hook |

## Security and errors

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| API-9 | Separate algorithm guarantees from provider assurance. Preserve tri-state requirements and default-enabled `disabled=false`; do not equate FIPS algorithm approval with module certification. | `api/proto/types/implementation.proto:16`; `api/proto/types/implementation.proto:202`; `api/proto/types/implementation.proto:183`; `api/proto/services/provider_service.proto:227` | review; consumer matching tests |
| R5.5 | Never log key bytes, PINs or credentials. Use provider-instance secret references, not per-operation credentials. This also applies to message dumps/String methods. | `citius-plans/GOLDEN_RULES.md:70`; `api/proto/types/implementation.proto:276`; `api/proto/messages/key_management.proto:96`; `citius-provider-go/gen/provider/key_management.pb.go:117` | review; no generated redaction mechanism |
| API-8 | Keep schema error classification distinct from actual transport behavior. CryptoErrorCode documents ErrorInfo details; live ToStatusError presently returns code plus outer message without details. | `api/proto/types/common.proto:786`; `citius-server/internal/grpc/status/status.go:41`; `citius-server/internal/grpc/status/status.go:47` | review; consumer transport tests |

R5.1 is the default operation-response boundary, not a claim that explicit
ImportKey/ExportKey contain no material. Their public fields are intentional
exceptions: `api/proto/messages/key_management.proto:334`; `api/proto/messages/key_management.proto:358`.
R5.2's historic `extractable` wording now maps to `KeyExportability`; do not re-add
the removed bool: `api/proto/messages/key_management.proto:167`; `api/proto/types/common.proto:213`.

## Generation, supply chain and commits

| ID | Rule | Evidence (path:line) | Enforced |
|---|---|---|---|
| API-10 | Public bindings publish from api main/v* or manual dispatch; provider bindings publish from server provider-v* or dispatch. Generated updates are reviewed in destination PRs except Python's documented first-main bootstrap. | `api/.github/workflows/publish-citius-api-go.yml:11`; `api/.github/workflows/publish-citius-api-python.yml:8`; `api/.github/workflows/publish-citius-api-python.yml:139`; `citius-server/.github/workflows/publish-citius-provider-go.yml:17` | CI; source/consumer review |
| API-11 | Preserve locked schema dependency commits/digests; explicitly review changes to plugin versions and lockfile. Do not run the dependency-updating wrapper as if it were the CI generator command. | `api/proto/buf.lock:7`; `api/proto/buf.lock:12`; `api/proto/buf.gen.yaml:3`; `api/proto/build_proto.sh:87` | review; plugins currently only partly pinned |
| R6.1 | Explain why in comments; do not introduce plan/ticket IDs or phase/next-commit notes into code. Existing historic annotations are findings, not a template. | `citius-plans/GOLDEN_RULES.md:76`; `api/proto/types/algorithm_params.proto:17` | review here; no api diff hook |
| R6.6 | Stage explicit paths; never bypass hooks/amend; push only when requested. This repo has publication checks rather than make ci. | `citius-plans/GOLDEN_RULES.md:81`; `api/.github/workflows/publish-citius-api-go.yml:37` | review; no api pre-push CI hook |