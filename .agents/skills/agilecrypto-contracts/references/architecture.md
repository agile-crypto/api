# Contract architecture

Paths are relative to the Citius workspace root. Dependency arrows below mean “imports”, not release order.
Use the sibling Boundary and proto-sync skills for implementation details.

## Ownership and dependency direction

| Surface | Source → artifact / consumer | Evidence |
|---|---|---|
| Public wire | `api/proto` → `citius-api-go/gen/go/{types,messages,services}` and the separate Python distribution | `api/proto/messages/key_management.proto`; `api/proto/buf.gen.yaml` (`plugins["buf.build/protocolbuffers/go"].out`); `api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Assemble distribution tree"].run`) |
| Provider wire | `citius-server/proto/server/provider` → server generation staging → `citius-provider-go/gen/provider` | `citius-server/proto/server/provider/key_management.proto`; `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["Assemble citius-provider-go module tree"].run`) |
| Core storage | `citius-core/proto/store` → `citius-core/store` → domain wrappers and server storage adapters | `citius-core/proto/store/key.proto`; `citius-core/proto/buf.gen.yaml` (`plugins`); `citius-core/key/key_version.go` (`Version`); `citius-server/vault-storage/key/vault_repository.go` |
| Duplicate server storage | `proto/server/store` declares the same wire namespace but a different Go package and lacks the core provenance fields; it is outside provider publication | `citius-server/proto/server/store/key.proto` (`KeyVersion`); `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["buf generate"].run`) |
| Generated dependency | Provider bindings import the same public types/messages; they do not own conversion or policy | `citius-provider-go/gen/provider/key_management.pb.go` |
| Domain ports | Core imports public vocabulary and provider requests; `Backend` and optional capability interfaces define actual provider support | `citius-core/provider/backend.go` (`Backend`, `Signer`) |
| Server boundary | Handler → request factory → core orchestrator; handler errors → one status mapper | `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`KeyManagementHandler.keys`, `KeyManagementHandler.CreateKey`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`) |
| Native adapter | Server OpenSSL provider imports `ossl-go/ossl`; ossl-go does not become the Citius provider-wire source | `citius-server/internal/provider/openssl/provider.go` |
| Go SDK | `client` wraps public API RPC types and depends on citius-api-go only; in-process use goes through the server's public `embed` package, whose comment still names a go-sdk embedded submodule that go-sdk `main` does not have | `citius-go-sdk/client/crypto/client.go` (`execWithTimeout`); `citius-go-sdk/go.mod`; `citius-server/embed/embed.go` (`Config`) |
| Python and UI | Python SDK imports `citius_api.*`; UI pulls the SDK as an editable git submodule and creates SDK clients bound to a session token supplier | `citius-python-sdk/src/citius_sdk/services/key_management.py`; `citius-python-sdk/pyproject.toml` (`project`); `citius-ui/pyproject.toml` (`tool.uv.sources`); `citius-ui/src/citius_ui/grpc_client/client.py` (`CitiusClients.__init__`) |
| C ABI | Header-only C contract; `agc_types.h` is generated from a pinned public descriptor; the library is implemented in citius-rust; no Buf template generates C | `citius-c-api/README.md` (§ Layout); `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md` (§ Current pin); `citius-c-api/tools/gen_agc_types.py` |
| Change declarations | `design.md` declares contracts and flows; `impact.json` records actual symbol/caller/RPC impact | `citius-plans/PLAN_FORMAT.md`; `citius-plans/README.md` |

The import direction is consumer → contracts; the release order is source → generated bindings → consumers.
Public and provider protocols are distinct: public `caas.crypto.v1.ProviderService` is not
provider-side `caas.provider.v1.ProviderIdentityService` or `KeyOrchestrationService`.
Do not publish storage messages as provider-go merely because both live under server `proto/server`.

## Golden-rule layer fences

| Boundary | Mechanism on `main` | Evidence / limit |
|---|---|---|
| Core vocabulary leaf | depguard `core-is-leaf` strict allowlist | `citius-core/.golangci.yml` (`core-is-leaf`); production root Go files |
| Error vocabulary leaf | depguard `errors-is-leaf`: stdlib plus gRPC codes | `citius-core/.golangci.yml` (`errors-is-leaf`); transport status objects are excluded |
| Domain sibling isolation | `policy-no-siblings`, `key-no-siblings`, `provider-no-siblings`, `template-no-siblings`, `crypto-no-siblings` | `citius-core/.golangci.yml` (`policy-no-siblings`, `key-no-siblings`, `provider-no-siblings`, `template-no-siblings`, `crypto-no-siblings`); `service/` is deliberately not fenced |
| Core vs adapters | review; GOLDEN_RULES §7 names depguard `core-no-adapters`, which core's config does not have | `citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks); `citius-core/.golangci.yml` (`depguard`) |
| Thin gRPC handlers | review; GOLDEN_RULES §7 names depguard `grpc-handlers-thin`, which server's config does not have | `citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks); `citius-server/.golangci.yml` (`depguard`) |
| Lifetime/conversion/remotability | review, not an import rule | `citius-plans/GOLDEN_RULES.md` (§ 1. Layering (DDD)) |

## Boundary pattern at the contract seam

| Pattern | Implemented seam | Evidence / deviation |
|---|---|---|
| Storage-proto domain wrapper | `key.Version` embeds canonical `store.KeyVersion` | `citius-core/key/key_version.go` (`Version`); older server duplicate is not equivalent |
| Port/adapter identity | `provider.Backend` takes generated provider request/response types | `citius-core/provider/backend.go` (`Backend`); optional `Signer`/`Cipher` are not every generated service |
| Use-case orchestration | Core service assigns key/version metadata and persists the entire GenerateKeyResponse | `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.generateAndPersistKey`) |
| Per-request factory | Handler invokes `h.keys(ctx)` rather than retaining a repository | `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`KeyManagementHandler.CreateKey`); lifetime/caching still review-only |
| Domain/transport separation | Core Code/Op/Message/Wrapped → northbound code/outer message | `citius-core/errors/errors.go` (`Error`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`); mapping is deliberately lossy |
| Core-owned response projection | `Metadata.ToProto` clones timestamps, TemplateInfo and ImplementationProperties | `citius-core/service/key/key_metadata.go` (`Metadata.ToProto`); not all mutable response fields are cloned |

Protobuf field numbers in GenerateKeyResponse are also persisted-data contracts.
Schema lint, Go build and handler import fences cannot prove stored-key migration, wrapping,
per-request safety, full RPC support or cross-language behavior; review those with the change's Contract table.