# Algorithm addition: architecture

## Source owners, not invented paths

| Owner | Responsibility | Evidence |
|---|---|---|
| api | AlgorithmDetails/TemplateInfo and parameter proto sources; catalog data | `api/proto/types/templates.proto:45`; `api/proto/types/templates.proto:267`; `api/proto/types/algorithm_params.proto:1` |
| citius-api-go | Generated public Go contracts, assembled from api/gen/go by publish workflow | `api/.github/workflows/publish-citius-api-go.yml:3`; `api/.github/workflows/publish-citius-api-go.yml:103` |
| citius-server proto/server/provider | Provider request/response/service sources | `citius-server/.github/workflows/publish-citius-provider-go.yml:3` |
| citius-provider-go | Generated provider messages at gen/provider, not concrete backend code | `citius-server/.github/workflows/publish-citius-provider-go.yml:98`; `citius-core/provider/backend.go:32` |
| citius-core/template | Load/validate catalog, match scope, retained-material shape | `citius-core/template/loader.go:44`; `citius-core/template/key_material_compatibility.go:22` |
| citius-core/provider | Backend/primitive ports, ID advertisement, property matching and transfer | `citius-core/provider/backend.go:58`; `citius-core/provider/registry.go:185`; `citius-core/provider/transfer.go:37` |
| citius-core/service | Choose servable templates/providers, construct typed requests and persist provider/template identity | `citius-core/service/key_orchestrator_impl.go:72`; `citius-core/service/key_orchestrator_impl.go:388` |
| citius-server internal/provider | Software/CIRCL and OpenSSL algorithm dispatch and key codecs | `citius-server/internal/provider/software/provider.go:89`; `citius-server/internal/provider/openssl/provider.go:138` |
| ossl-go/ossl | Independent Go-to-libcrypto adapter; no API/core/protocol dependency | `ossl-go/go.mod:1`; `ossl-go/README.md:6` |

The older OpenSSL plan's `internal/provider/backend.go` and `internal/provider/output.go` do not exist.
Actual ports/output helpers are `citius-core/provider/backend.go` and `citius-core/provider/output.go`.

## Actual execution flow

1. Server reads configured catalog through core LoadStandardCatalog and a Vault-backed template registry (`citius-server/internal/cmd/server/wire.go:161`).
2. Core validates each TemplateInfo with protovalidate and its accepted-digest rule, then registers it (`citius-core/template/loader.go:61`).
3. Server constructs/registers software, default OpenSSL and optional named FIPS instance, then validates IDs/interfaces against templates (`citius-server/internal/cmd/server/wire.go:166`; `citius-server/internal/app/validate.go:30`).
4. KeyOrchestrator selects a policy/scope-compatible template that a provider can serve and calls Registry.Match with provider pin/requirements (`citius-core/service/key_orchestrator_impl.go:72`; `citius-core/service/key_orchestrator_impl.go:400`).
5. GenerateKey receives the template's typed AlgorithmDetails; its full output/encoding response is persisted with the template ID and provider Name (`citius-core/service/key_orchestrator_impl.go:407`; `citius-core/service/key_orchestrator_impl.go:442`).
6. Later crypto calls route by the stored provider ID, not by a fresh default algorithm choice (`citius-core/service/crypto_orchestrator_impl.go:169`).
7. Discovery returns cloned TemplateInfo, including algorithm parameters; it is not an algorithm-hidden API (`citius-server/internal/grpc/discovery/list_templates.go:93`).

## Dependency fences

| Boundary | Mechanism | Evidence |
|---|---|---|
| Core may not depend on adapters | depguard core-no-adapters | `citius-core/.golangci.yml:134` |
| Root vocabulary/errors are leaves | core-is-leaf and errors-is-leaf | `citius-core/.golangci.yml:30`; `citius-core/.golangci.yml:43` |
| template/provider/key/policy/crypto siblings isolated | template-no-siblings, provider-no-siblings and peer rules | `citius-core/.golangci.yml:93`; `citius-core/.golangci.yml:80` |
| Handlers do not implement/provider-call crypto | server grpc-handlers-thin | `citius-server/.golangci.yml:36` |
| Cross-context startup checks | internal/app owns imports of template and provider | `citius-server/internal/app/validate.go:7` |
| FFI has no domain dependencies | One ossl package with C+stdlib imports; no depguard configured there | `ossl-go/go.mod:1`; `ossl-go/Makefile:74` |

Do not move template/provider consistency into either sibling core package merely to reuse a helper.
Do not put C types/cgo or concrete providers behind handler factories.

## Boundary pattern and deviations

| Pattern | Current use | Evidence |
|---|---|---|
| Ports/adapters | Core Backend and optional primitive interfaces; server concrete implementations | `citius-core/provider/backend.go:58`; `citius-server/internal/provider/openssl/provider.go:569` |
| Thin handlers/factories | Discovery holds Template RegistryFactory and clones results | `citius-server/internal/grpc/discovery/discovery_handler.go:18`; `citius-server/internal/grpc/discovery/list_templates.go:93` |
| Storage proto domain wrappers | Key/Version persist IDs and opaque provider response; Template instead wraps public TemplateInfo | `citius-core/service/key_orchestrator_impl.go:424`; `citius-core/template/template.go:25` |
| Functional options | OpenSSL WithName/WithFIPS, ossl key/cipher options | `citius-server/internal/provider/openssl/options.go:10`; `ossl-go/ossl/pkey.go:35` |
| Structured domain errors | Provider request/parse errors wrapped at server boundary, not inside ossl | `citius-server/internal/provider/openssl/sign.go:22`; `ossl-go/ossl/errors_common.go:20` |
| Stateless provider keys | Parse caller bytes into per-operation Key; immediately defer Close | `citius-server/internal/provider/openssl/mldsa.go:118` |
| Shared immutable capabilities | OpenSSL derives sorted ID list once, returns copy | `citius-server/internal/provider/openssl/capability.go:106`; `citius-server/internal/provider/openssl/capability.go:122` |
| No domain logic in wrapper | No policy, template IDs, request context or generated messages in ossl | `ossl-go/go.mod:1`; `ossl-go/README.md:6` |

Provider optional interface presence and ID existence do not prove every parameter combination or each operation works.
`app.ValidateProviderCapabilities` checks only template lookup and required interface presence (`citius-server/internal/app/validate.go:50`).
The shared provider output contract test hardcodes software/loopback and currently omits OpenSSL (`citius-server/internal/provider/contract_test.go:27`).

## Change impact

- New parameter under an existing arm: catalog, actual provider helper/advertisement and tests; no automatic schema regeneration.
- New typed arm: proto sources/generated bindings, metadata/dispatch switches, core shape validators and affected providers.
- New operation family: core optional port/capability and orchestrator path plus server provider and handler tests.
- New OpenSSL-only binding surface: ossl cgo implementation, names/options/capabilities as applicable, !cgo mirror, binding gate, then tagged dependency consumption.
- Retaining/migrating keys: typed shape, provider TransferCapabilities, codecs, stored metadata and both-direction interoperability.
- Do not automatically register a new provider instance or broaden policy when only an existing backend gains an algorithm.

Reviewed revisions: api `60aa503`, core `2d50ccb`, server `7df13bd`, ossl-go `279f497`, provider bindings `f185551`.
These are repository anchors, not a claim that every uncommitted change is published. The catalog's add-algorithm SHA anchors citius-server.