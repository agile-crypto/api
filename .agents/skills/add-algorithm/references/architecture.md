# Algorithm addition: architecture

## Source owners, not invented paths

| Owner | Responsibility | Evidence |
|---|---|---|
| api | AlgorithmDetails/TemplateInfo and parameter proto sources; catalog data | `api/proto/types/templates.proto` (`AlgorithmDetails`, `TemplateInfo`); `api/proto/types/algorithm_params.proto` |
| citius-api-go | Generated public Go contracts, assembled from api/gen/go by publish workflow | `api/.github/workflows/publish-citius-api-go.yml` (`name`, `publish.steps["Assemble citius-api-go module tree"].run`) |
| citius-server proto/server/provider | Provider request/response/service sources | `citius-server/.github/workflows/publish-citius-provider-go.yml` (`name`) |
| citius-provider-go | Generated provider messages at gen/provider, not concrete backend code | `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["go mod tidy and build"].run`); `citius-core/provider/backend.go` |
| citius-core/template | Load/validate catalog, match scope, retained-material shape | `citius-core/template/loader.go` (`LoadStandardCatalog`); `citius-core/template/key_material_compatibility.go` (`KeyMaterialProfileFor`) |
| citius-core/provider | Backend/primitive ports, ID advertisement, property matching and transfer | `citius-core/provider/backend.go` (`Backend`); `citius-core/provider/registry.go` (`registry.Match`); `citius-core/provider/transfer.go` |
| citius-core/service | Choose servable templates/providers, construct typed requests and persist provider/template identity | `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.pickTemplate`, `generateKeyMaterial`) |
| citius-server internal/provider | Software/CIRCL and OpenSSL algorithm dispatch and key codecs | `citius-server/internal/provider/software/provider.go` (`Provider.GenerateKey`); `citius-server/internal/provider/openssl/provider.go` (`Provider.GenerateKey`) |
| ossl-go/ossl | Independent Go-to-libcrypto adapter; no API/core/protocol dependency | `ossl-go/go.mod`; `ossl-go/README.md` (§ ossl-go) |

The older OpenSSL plan's `internal/provider/backend.go` and `internal/provider/output.go` do not exist.
Actual ports/output helpers are `citius-core/provider/backend.go` and `citius-core/provider/output.go`.

## Actual execution flow

1. Server reads configured catalog through core LoadStandardCatalog and a Vault-backed template registry (`citius-server/internal/cmd/server/wire.go` (`buildTemplateRegistry`)).
2. Core validates each TemplateInfo with protovalidate and its accepted-digest rule, then registers it (`citius-core/template/loader.go` (`LoadStandardCatalog`)).
3. Server constructs/registers software, default OpenSSL and optional named FIPS instance, then validates IDs/interfaces against templates (`citius-server/internal/cmd/server/wire.go`; `citius-server/internal/app/validate.go` (`ValidateProviderCapabilities`)).
4. KeyOrchestrator selects a policy/scope-compatible template that a provider can serve and calls Registry.Match with provider pin/requirements (`citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.pickTemplate`, `keyOrchestrator.servable`)).
5. GenerateKey receives the template's typed AlgorithmDetails; its full output/encoding response is persisted with the template ID and provider Name (`citius-core/service/key/key_orchestrator_impl.go` (`generateKeyMaterial`, `keyOrchestrator.generateAndPersistKey`)).
6. Later crypto calls route by the stored provider ID, not by a fresh default algorithm choice (`citius-core/service/crypto/crypto_orchestrator_impl.go` (`cryptoOrchestrator.Sign`)).
7. Discovery returns cloned TemplateInfo, including algorithm parameters; it is not an algorithm-hidden API (`citius-server/internal/grpc/discovery/list_templates.go` (`templateInfo`)).

## Dependency fences

| Boundary | Mechanism | Evidence |
|---|---|---|
| Core may not depend on adapters | review: no adapter depguard rule on `main` (GOLDEN_RULES §7 proposes `core-no-adapters`) | `citius-core/.golangci.yml` (`depguard`); `citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks) |
| Root vocabulary/errors are leaves | core-is-leaf and errors-is-leaf | `citius-core/.golangci.yml` (`core-is-leaf`, `errors-is-leaf`) |
| template/provider/key/policy/crypto siblings isolated | template-no-siblings, provider-no-siblings and peer rules | `citius-core/.golangci.yml` (`template-no-siblings`, `provider-no-siblings`) |
| Handlers do not implement/provider-call crypto | review: no handler depguard rule on `main` (§7 proposes `grpc-handlers-thin`) | `citius-server/.golangci.yml` (`depguard`); `citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks) |
| Cross-context startup checks | internal/app owns imports of template and provider | `citius-server/internal/app/validate.go` |
| FFI has no domain dependencies | One ossl package with C+stdlib imports; no depguard configured there | `ossl-go/go.mod`; `ossl-go/Makefile` (target `vet`) |

Do not move template/provider consistency into either sibling core package merely to reuse a helper.
Do not put C types/cgo or concrete providers behind handler factories.

## Boundary pattern and deviations

| Pattern | Current use | Evidence |
|---|---|---|
| Ports/adapters | Core Backend and optional primitive interfaces; server concrete implementations | `citius-core/provider/backend.go` (`Backend`); `citius-server/internal/provider/openssl/provider.go` |
| Thin handlers/factories | Discovery holds Template RegistryFactory and clones results | `citius-server/internal/grpc/discovery/discovery_handler.go` (`AlgorithmDiscoveryHandler`); `citius-server/internal/grpc/discovery/list_templates.go` (`templateInfo`) |
| Storage proto domain wrappers | Key/Version persist IDs and opaque provider response; Template instead wraps public TemplateInfo | `citius-core/key/key_version.go` (`Version`); `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.generateAndPersistKey`); `citius-core/template/template.go` |
| Functional options | OpenSSL WithName/WithFIPS, ossl key/cipher options | `citius-server/internal/provider/openssl/options.go` (`Option`); `ossl-go/ossl/pkey.go` (`KeyOption`) |
| Structured domain errors | Provider request/parse errors wrapped at server boundary, not inside ossl | `citius-server/internal/provider/openssl/sign.go` (`parsePrivateKey`); `ossl-go/ossl/errors_common.go` (`Error`) |
| Stateless provider keys | Parse caller bytes into per-operation Key; immediately defer Close | `citius-server/internal/provider/openssl/mldsa.go` (`signMLDSA`) |
| Shared immutable capabilities | OpenSSL derives sorted ID list once, returns copy | `citius-server/internal/provider/openssl/capability.go` (`deriveAlgorithms`, `Provider.SupportedAlgorithms`) |
| No domain logic in wrapper | No policy, template IDs, request context or generated messages in ossl | `ossl-go/go.mod`; `ossl-go/README.md` (§ ossl-go) |

Provider optional interface presence and ID existence do not prove every parameter combination or each operation works.
`app.ValidateProviderCapabilities` checks only template lookup and required interface presence (`citius-server/internal/app/validate.go` (`ValidateProviderCapabilities`)).
The shared provider output contract test hardcodes software/loopback and currently omits OpenSSL (`citius-server/internal/provider/contract_test.go` (`TestBackends_alwaysSetProviderOutput`)).

## Change impact

- New parameter under an existing arm: catalog, actual provider helper/advertisement and tests; no automatic schema regeneration.
- New typed arm: proto sources/generated bindings, metadata/dispatch switches, core shape validators and affected providers.
- New operation family: core optional port/capability and orchestrator path plus server provider and handler tests.
- New OpenSSL-only binding surface: ossl cgo implementation, names/options/capabilities as applicable, !cgo mirror, binding gate, then tagged dependency consumption.
- Retaining/migrating keys: typed shape, provider TransferCapabilities, codecs, stored metadata and both-direction interoperability.
- Do not automatically register a new provider instance or broaden policy when only an existing backend gains an algorithm.
These are repository anchors, not a claim that every uncommitted change is published. The catalog's add-algorithm SHA anchors citius-server.