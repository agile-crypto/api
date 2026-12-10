# API architecture

Evidence paths are relative to the Citius workspace root and describe `main`.

## Contract layer, not an application

The specification's bounded concerns are key lifecycle, cryptographic operations,
key establishment, governance, discovery and provider administration.
They are service contracts, not Go domain packages in this repo.
Runtime orchestration, repositories and crypto implementations live downstream.

| Boundary | Owner | Evidence |
|---|---|---|
| Public wire vocabulary | One `caas.crypto.v1` package across first-party sources | `api/proto/api.proto`; `api/proto/types/common.proto` |
| Shared types | `types/`: scopes, algorithm/configuration types, templates and provider properties | `api/proto/types/common.proto` (`ScopeSpecification.generic_secret`); `api/proto/types/templates.proto` (`TemplateInfo`) |
| Operation contracts | `messages/`; shared metadata and key metadata are reused across families | `api/proto/messages/encryption.proto`; `api/proto/messages/key_encapsulation.proto` |
| Service/discovery contracts | `services/`; discovery and provider requests are defined beside their services | `api/proto/services/discovery_service.proto` (`AlgorithmDiscoveryService`); `api/proto/services/provider_service.proto` (`ProviderService`) |
| Catalog data | Standard templates, not a list of deployed providers | `api/scripts/validate_standard_algorithms.py`; `api/proto/types/templates.proto` (`TemplateInfo.scoped_capabilities`) |
| Binding assembly | api workflows and `scripts/package_python_bindings.py` | `api/.github/workflows/publish-citius-api-go.yml` (`jobs.publish.steps["buf generate"]`); `api/scripts/package_python_bindings.py` (`assemble`) |
| Provider wire API | Separate `caas.provider.v1` package in server sources | `citius-server/proto/server/provider/identity.proto` |
| Persistence | Core storage schema and adapters, not public request messages | `citius-core/proto/store/key.proto` (`KeyVersion`) |

## Dependency direction

The compile dependency is consumer → generated bindings; schema generation is source → output.
Do not confuse those arrows. API bindings do not import core or server.
`citius-provider-go` imports public API types/messages; the public module does not import it.

| Layer | Actual dependencies / boundary | Enforcement |
|---|---|---|
| Public `types` | Other types, well-known protobuf types, validation descriptors | Buf build and generated module build |
| Public `messages` | Types and other message families | Buf build; no sibling-domain depguard here |
| Public `services` | Messages/types, HTTP annotations and generated RPC/gateway runtimes | Buf build and generated module build |
| Core root | `citius-api-go/gen/go/types`, stdlib and its permitted vocabulary dependencies | Core depguard `core-is-leaf`; `citius-core/.golangci.yml` (`depguard.rules.core-is-leaf`) |
| Core conversions | `ScopeSpecificationFromProto`, `ToProto`, key metadata conversion | R1.6 review; `citius-core/scope_specification.go` (`ScopeSpecificationFromProto`); `citius-core/service/key/key_metadata.go` (`Metadata.ToProto`) |
| Core provider port | Generated provider requests/responses and optional primitive capability interfaces | R1.7 review; `citius-core/provider/backend.go` (`Backend`) |
| Server handlers | Public generated service interfaces and core orchestration | `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`KeyManagementHandler.keys`) |

No `.golangci.yml`, depguard/forbidigo rules, Makefile or tracked hooks exist in the
api tree on main. Do not claim that downstream Go lint enforces this schema repo.
The four package-layout lint exceptions are deliberate, not a layering violation:
`api/proto/buf.yaml` (`lint.except`).

## Boundary-pattern mapping

| Pattern | Where used / not used | Evidence |
|---|---|---|
| Layered protobuf contracts | Public, provider and storage schemas are distinct; domain wrappers are downstream | `citius-core/proto/store/key.proto`; `citius-server/proto/server/provider/identity.proto` |
| Remotable ports | Provider RPC messages are the Go port's type identity; adapters forward those messages | `citius-core/provider/backend.go` (`Backend`) |
| Thin handlers / request factories | Server obtains a per-request core orchestrator, not an API-repo repository | `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`KeyManagementHandler.keys`, `KeyManagementHandler.CreateKey`) |
| Structured domain errors | Core owns domain errors; server maps them to gRPC; generated stubs return standard gRPC Unimplemented | `citius-server/internal/grpc/status/status.go` (`ToStatusError`); `citius-api-go/gen/go/services/crypto_service_grpc.pb.go` |
| Repository/KMS/four-field storage wrappers | Not implemented in api; storage has ciphertext/plaintext separation downstream | `citius-core/proto/store/key.proto` (`KeyVersion`) |
| Functional options | Not a public wire encoding; ports use explicit messages | `citius-plans/GOLDEN_RULES.md`; `citius-core/provider/backend.go` (`Backend`) |
| Field masks | Provider-instance update is expressly full replacement, not Boundary's MaskManager pattern | `api/proto/services/provider_service.proto` (`UpdateProviderInstanceRequest`) |
| Log data classification | No generated secret-redaction tags or Boundary event/audit pipeline is supplied by this repo | `citius-provider-go/gen/provider/key_management.pb.go` (`GenerateKeyResponse.KeyMaterial`) |

Boundary design prose is contextual evidence, not an instruction to add repositories,
KMS wrappers or authorization code to a generated contract module.

## Design reading order

Read `api.wiki/01-Intent-Based-API-Design.md` through `api.wiki/14-End-to-End-Workflows.md`
for rationale. Use the actual proto for names,
field numbers, defaults and allowed inputs. Pages 02, 04 and 06 explain input-shape,
filter-property and parameter-ownership distinctions, but contain stale examples.
`api/docs/SCOPE_DESIGN_SUMMARY.md` and `api/proto/API_DESIGN_PHILOSOPHY.md` are design prose, not the contract.
No historic permission to renumber pre-release fields is a current rule (API-2).
See findings for exact disagreements, including XTS incorrectly described as AEAD.