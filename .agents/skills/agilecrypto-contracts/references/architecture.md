# Contract architecture

Paths are relative to the Citius workspace root. Dependency arrows below mean “imports”, not release order.
Use the sibling Boundary and proto-sync skills for implementation details.

## Ownership and dependency direction

| Surface | Source → artifact / consumer | Evidence |
|---|---|---|
| Public wire | `api/proto` → `citius-api-go/gen/go/{types,messages,services}` and the separate Python distribution | `api/proto/messages/key_management.proto:5`; `api/proto/buf.gen.yaml:4`; `api/.github/workflows/publish-citius-api-python.yml:67` |
| Provider wire | `citius-server/proto/server/provider` → server generation staging → `citius-provider-go/gen/provider` | `citius-server/proto/server/provider/key_management.proto:3`; `citius-server/.github/workflows/publish-citius-provider-go.yml:85` |
| Core storage | `citius-core/proto/store` → `citius-core/store` → domain wrappers and server storage adapters | `citius-core/proto/store/key.proto:4`; `citius-core/Makefile:116`; `citius-core/key/key_version.go:9`; `citius-server/vault-storage/key/vault_repository.go:12` |
| Duplicate server storage | `proto/server/store` still declares the same wire namespace but a different Go package and older fields; it is outside provider publication | `citius-server/proto/server/store/key.proto:3`; `citius-server/proto/server/store/key.proto:4`; `citius-server/.github/workflows/publish-citius-provider-go.yml:47` |
| Generated dependency | Provider bindings import the same public types/messages; they do not own conversion or policy | `citius-provider-go/gen/provider/key_management.pb.go:11`; `citius-provider-go/gen/provider/key_management.pb.go:12` |
| Domain ports | Core imports public vocabulary and provider requests; `Backend` and optional capability interfaces define actual provider support | `citius-core/provider/backend.go:30`; `citius-core/provider/backend.go:58`; `citius-core/provider/backend.go:82` |
| Server boundary | Handler → request factory → core orchestrator; handler errors → one status mapper | `citius-server/internal/grpc/keymanagement/key_management_handler.go:29`; `citius-server/internal/grpc/keymanagement/key_management_handler.go:64`; `citius-server/internal/grpc/status/status.go:41` |
| Native adapter | Server OpenSSL provider imports `ossl-go/ossl`; ossl-go does not become the Citius provider-wire source | `citius-server/internal/provider/openssl/provider.go:25`; `citius-server/internal/provider/openssl/provider.go:30` |
| Go SDK | `client` wraps API RPC types; `embedded` is a separately versioned module that can depend on server | `citius-go-sdk/client/crypto/rpc_client.go:6`; `citius-go-sdk/client/crypto/client.go:66`; `citius-go-sdk/embedded/go.mod:6` |
| Python and UI | Python SDK imports `citius_api.*`; UI creates SDK clients bound to a session token supplier | `citius-python-sdk/src/citius_sdk/services/key_management.py:6`; `citius-python-sdk/pyproject.toml:14`; `citius-ui/src/citius_ui/grpc_client/client.py:12`; `citius-ui/src/citius_ui/grpc_client/client.py:54` |
| C ABI | Handwritten C service/metadata projection, generated vocabulary, private pinned descriptor; no public/provider Buf template generates C | `citius-c-api/README.md:23`; `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md:8`; `api/proto/buf.gen.yaml:3`; `api/proto/buf.gen.python.yaml:4` |
| Change declarations | `design.md` declares contracts and flows; `impact.json` records actual symbol/caller/RPC impact | `citius-plans/PLAN_FORMAT.md:39`; `citius-plans/README.md:30` |

The import direction is consumer → contracts; the release order is source → generated bindings → consumers.
Public and provider protocols are distinct: public `caas.crypto.v1.ProviderService` is not
provider-side `caas.provider.v1.ProviderIdentityService` or `KeyOrchestrationService`.
Do not publish storage messages as provider-go merely because both live under server `proto/server`.

## Golden-rule layer fences

| Boundary | Named mechanical rule | Evidence / limit |
|---|---|---|
| Core vocabulary leaf | depguard `core-is-leaf` strict allowlist | `citius-core/.golangci.yml:30`; production root Go files |
| Error vocabulary leaf | depguard `errors-is-leaf`: stdlib plus gRPC codes | `citius-core/.golangci.yml:42`; transport status objects are excluded |
| Domain sibling isolation | `policy-no-siblings`, `key-no-siblings`, `provider-no-siblings`, `template-no-siblings`, `crypto-no-siblings` | `citius-core/.golangci.yml:55`; `citius-core/.golangci.yml:68`; `citius-core/.golangci.yml:81`; `citius-core/.golangci.yml:94`; `citius-core/.golangci.yml:109` |
| Core vs adapters | depguard `core-no-adapters` | `citius-core/.golangci.yml:125`; non-test code; includes `grpc/status` |
| Thin gRPC handlers | depguard `grpc-handlers-thin` | `citius-server/.golangci.yml:37`; non-test `internal/grpc`; provider port messages are intentionally allowed |
| Lifetime/conversion/remotability | review, not an import rule | `citius-plans/GOLDEN_RULES.md:20`; `citius-plans/GOLDEN_RULES.md:21`; `citius-plans/GOLDEN_RULES.md:24` |

## Boundary pattern at the contract seam

| Pattern | Implemented seam | Evidence / deviation |
|---|---|---|
| Storage-proto domain wrapper | `key.Version` embeds canonical `store.KeyVersion` | `citius-core/key/key_version.go:16`; older server duplicate is not equivalent |
| Port/adapter identity | `provider.Backend` takes generated provider request/response types | `citius-core/provider/backend.go:58`; optional `Signer`/`Cipher` are not every generated service |
| Use-case orchestration | Core service assigns key/version metadata and persists the entire GenerateKeyResponse | `citius-core/service/key_orchestrator_impl.go:420`; `citius-core/service/key_orchestrator_impl.go:428` |
| Per-request factory | Handler invokes `h.keys(ctx)` rather than retaining a repository | `citius-server/internal/grpc/keymanagement/key_management_handler.go:64`; lifetime/caching still review-only |
| Domain/transport separation | Core Code/Op/Message/Wrapped → northbound code/outer message | `citius-core/errors/errors.go:22`; `citius-server/internal/grpc/status/status.go:47`; mapping is deliberately lossy |
| Core-owned response projection | KeyMetadata.ToProto clones catalogue/implementation messages | `citius-core/service/key_metadata.go:71`; `citius-core/service/key_metadata.go:106`; `citius-core/service/key_metadata.go:109`; not all mutable response fields are cloned |

Protobuf field numbers in GenerateKeyResponse are also persisted-data contracts.
Schema lint, Go build and handler import fences cannot prove stored-key migration, wrapping,
per-request safety, full RPC support or cross-language behavior.