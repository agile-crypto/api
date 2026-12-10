# API architecture

Evidence paths are relative to the Citius workspace root. Snapshot: `api@60aa503`.

## Contract layer, not an application

The specification's bounded concerns are key lifecycle, cryptographic operations,
key establishment, governance, discovery and provider administration.
They are service contracts, not Go domain packages in this repo.
Runtime orchestration, repositories and crypto implementations live downstream.

| Boundary | Owner | Evidence |
|---|---|---|
| Public wire vocabulary | One `caas.crypto.v1` package across first-party sources | `api/proto/api.proto:5`; `api/proto/types/common.proto:5` |
| Shared types | `types/`: scopes, algorithm/configuration types, templates and provider properties | `api/proto/types/common.proto:541`; `api/proto/types/templates.proto:267` |
| Operation contracts | `messages/`; shared metadata and key metadata are reused across families | `api/proto/messages/encryption.proto:9`; `api/proto/messages/key_encapsulation.proto:10` |
| Service/discovery contracts | `services/`; discovery and provider requests are defined beside their services | `api/proto/services/discovery_service.proto:64`; `api/proto/services/provider_service.proto:37` |
| Catalog data | Standard templates, not a list of deployed providers | `api/scripts/validate_standard_algorithms.py:18`; `api/proto/types/templates.proto:296` |
| Binding assembly | api workflows and `scripts/package_python_bindings.py` | `api/.github/workflows/publish-citius-api-go.yml:41`; `api/scripts/package_python_bindings.py:49` |
| Provider wire API | Separate `caas.provider.v1` package in server sources | `citius-server/proto/server/provider/identity.proto:3` |
| Persistence | Core storage schema and adapters, not public request messages | `citius-core/proto/store/key.proto:4`; `citius-core/proto/store/key.proto:33` |

## Dependency direction

The compile dependency is consumer → generated bindings; schema generation is source → output.
Do not confuse those arrows. API bindings do not import core or server.
`citius-provider-go` imports public API types/messages; the public module does not import it.

| Layer | Actual dependencies / boundary | Enforcement |
|---|---|---|
| Public `types` | Other types, well-known protobuf types, validation descriptors | Buf build and generated module build |
| Public `messages` | Types and other message families | Buf build; no sibling-domain depguard here |
| Public `services` | Messages/types, HTTP annotations and generated RPC/gateway runtimes | Buf build and generated module build |
| Core root | `citius-api-go/gen/go/types`, stdlib and its permitted vocabulary dependencies | Core depguard `core-is-leaf`; `citius-core/.golangci.yml:30` |
| Core conversions | `ScopeSpecificationFromProto`, `ToProto`, key metadata conversion | R1.6 review; `citius-core/scope_specification.go:164`; `citius-core/service/key_metadata.go:71` |
| Core provider port | Generated provider requests/responses and optional primitive capability interfaces | R1.7 review; `citius-core/provider/backend.go:30`; `citius-core/provider/backend.go:58` |
| Server handlers | Public generated service interfaces and core orchestration | `citius-server/internal/grpc/keymanagement/key_management_handler.go:7`; `citius-server/internal/grpc/keymanagement/key_management_handler.go:29` |

No `.golangci.yml`, depguard/forbidigo rules, Makefile or tracked hooks exist in the
reviewed api tree. Do not claim that downstream Go lint enforces this schema repo.
The four package-layout lint exceptions are deliberate, not a layering violation:
`api/proto/buf.yaml:13`; `api/proto/buf.yaml:16`; `api/proto/buf.yaml:17`; `api/proto/buf.yaml:18`.

## Boundary-pattern mapping

| Pattern | Where used / not used | Evidence |
|---|---|---|
| Layered protobuf contracts | Public, provider and storage schemas are distinct; domain wrappers are downstream | `citius-server/Boundary-Patterns/Boundary (HashiCorp)/Overview design patterns.md:7`; `citius-core/proto/store/key.proto:4`; `citius-server/proto/server/provider/identity.proto:3` |
| Remotable ports | Provider RPC messages are the Go port's type identity; adapters forward those messages | `citius-core/provider/backend.go:30`; `citius-core/provider/backend.go:61` |
| Thin handlers / request factories | Server obtains a per-request core orchestrator, not an API-repo repository | `citius-server/internal/grpc/keymanagement/key_management_handler.go:29`; `citius-server/internal/grpc/keymanagement/key_management_handler.go:64` |
| Structured domain errors | Core owns domain errors; server maps them to gRPC; generated stubs return standard gRPC Unimplemented | `citius-server/internal/grpc/status/status.go:41`; `citius-api-go/gen/go/services/crypto_service_grpc.pb.go:15` |
| Repository/KMS/four-field storage wrappers | Not implemented in api; storage has ciphertext/plaintext separation downstream | `citius-core/proto/store/key.proto:33`; `citius-core/proto/store/key.proto:37` |
| Functional options | Not a public wire encoding; ports use explicit messages | `citius-plans/GOLDEN_RULES.md:24`; `citius-core/provider/backend.go:61` |
| Field masks | Provider-instance update is expressly full replacement, not Boundary's MaskManager pattern | `api/proto/services/provider_service.proto:193`; `citius-server/Boundary-Patterns/Boundary (HashiCorp)/Overview design patterns.md:14` |
| Log data classification | No generated secret-redaction tags or Boundary event/audit pipeline is supplied by this repo | `citius-provider-go/gen/provider/key_management.pb.go:117`; `citius-server/Boundary-Patterns/Boundary (HashiCorp)/Overview design patterns.md:18` |

Boundary design prose is contextual evidence, not an instruction to add repositories,
KMS wrappers or authorization code to a generated contract module.

## Design reading order

Read `api.wiki/01-Intent-Based-API-Design.md` through `14-End-to-End-Workflows.md`
for rationale; all fourteen pages were reviewed. Use the actual proto for names,
field numbers, defaults and allowed inputs. Pages 02, 04 and 06 explain input-shape,
filter-property and parameter-ownership distinctions, but contain stale examples.
`citius-server/docs/API_PHILOSOPHY.md`, `PROTO_API_STATUS.md`,
`PROTO_API_AUDIT_PLAN.md` and `BUF_VALIDATION_GUIDE.md` are older evidence.
The audit's historic permission to renumber pre-release fields is not a current rule.
See findings for exact disagreements, including XTS incorrectly described as AEAD.