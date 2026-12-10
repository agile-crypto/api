---
name: intent-api-design
description: "Review Citius RPC, message, domain and SDK changes against the intent-based API: scopes, typed parameters, templates, properties, policy and metadata. Use before planning or reviewing public cryptographic contracts and their consumers."
---
# Intent-based API design review

Review actual schema and consumers before using a design example. Record a failure
with workspace-relative path and symbol and a concrete request/response consequence.
Evidence is each repo's default branch.

## Source of truth

Public sources are `api/proto/{types,messages,services}/`, wire package `caas.crypto.v1`.
Provider sources are `citius-server/proto/server/provider/`, wire package `caas.provider.v1`.
Runtime conversions and policy/orchestration live in core; bindings carry transport types.
Read `api.wiki/01-Intent-Based-API-Design.md` through `14-End-to-End-Workflows.md`
for rationale, not literal field/Go examples. `api/proto/API_DESIGN_PHILOSOPHY.md`
states the field-presence conventions. Use current proto/code when prose disagrees.

## Review questions

| Check | Current contract / evidence |
|---|---|
| Scope, not algorithm-shaped intent | A scope names caller input shape and a primitive security boundary. Do not invent per-algorithm or PQ-only scopes. `api/proto/types/common.proto` (`ScopeSpecification`). |
| Explicit selection is allowed | Create/Transform scope and optional template_id are separate fields, NOT an XOR oneof. Current core requires policy and concrete scope even when template_id is pinned; template must match scope/policy. `api/proto/messages/key_management.proto` (`CreateKeyRequest`); `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.CreateKey`). |
| Three parameter owners | Templates own key size/curve/padding/configured hash; providers own nonce/IV/output encoding; callers supply application AAD, domain context, tweak or KDF inputs. Operational inputs must not be abstracted away. `api/proto/types/templates.proto` (`AlgorithmDetails`); `api/proto/types/operation_params.proto` (`AeadEncryptParams`, `XtsEncryptParams.tweak`); `api/proto/messages/metadata.proto` (`ProviderOutput`). |
| Typed and explicit inputs | Required public scope_params oneofs distinguish NoParams from missing intent. Protovalidate needs an explicit runtime call; descriptors alone do not validate. `api/proto/messages/encryption.proto` (`EncryptRequest`); `api/proto/types/operation_params.proto` (`NoParams`); `citius-server/internal/provider/software/reqvalidate.go` (`validateRequest`). |
| Presence and properties | Optional false is different from unstated. Keep required filter properties in ScopeSpecification and informational guarantees in scoped capabilities with template-level fallback; do not equate FIPS approval with module certification. `api/proto/types/common.proto` (`UniversalSecurityProperties`); `api/proto/types/templates.proto` (`ScopedCapabilities.security_guarantees`, `TemplateInfo.security_guarantees`); `api/proto/types/implementation.proto`. |
| Primitive separation | XTS is disk confidentiality, not AEAD. Use disk_encryption/DISK_ENCRYPTION_SCOPE_STANDARD and its tweak contract, not stale AEAD_SCOPE_TWEAKABLE examples. `api/proto/types/common.proto` (`DiskEncryptionScope`, `ScopeSpecification`); `api/proto/types/operation_params.proto` (`XtsEncryptParams`). |
| Metadata ownership and replay | Preserve complete metadata: uint32 key_version, typed provider_output, api_version, user_context and digest_hash. User context is NOT authenticated identity. Providers return output only; core owns the envelope. `api/proto/messages/metadata.proto` (`OperationMetadata`, `OperationMetadata.digest_hash`). |
| Prehashed signatures | DigestSign chooses a key-accepted hash and validates digest size; DigestVerify takes metadata.digest_hash, not a separate hash argument. `api/proto/types/common.proto` (`SignatureScopeSpec.accepted_digest_hashes`); `api/proto/messages/signing.proto` (`DigestSignRequest`, `DigestVerifyRequest`). |
| Discovery is not a universal RPC registry | ListTemplates/GetTemplate/ListScopes describe templates/scopes; ProviderService describes execution options. A new RPC is not automatically enumerated there. Non-artifact Update/Final/status calls need not invent metadata fields. `api/proto/services/discovery_service.proto` (`AlgorithmDiscoveryService`); `api/proto/messages/encryption.proto` (`EncryptUpdateResponse`, `EncryptMessageFinalResponse`). |
| Stable names and lifecycle | Rotate, transform, migrate, state transition and destroy have distinct contracts; use the key service, versions and explicit migration strategy. KEM returns named-key metadata, not public raw shared_secret bytes. `api/proto/services/key_management_service.proto` (`KeyManagementService`); `api/proto/messages/key_encapsulation.proto` (`EncapsulateKeyRequest`, `EncapsulateKeyResponse`). |
| Policy remains governance | Policy document is opaque with a format identifier. Authorization is distinct from template policy; adding a field/RPC is not proof that the consumer supports it. `api/proto/messages/policy.proto`; `citius-plans/GOLDEN_RULES.md`. |
| Deployment parity is verified, not assumed | Compare supported embedded and remote paths, errors, presence and metadata. The five-mode wiki is a design target; generated RPCs and deployment diagrams do not prove every mode is implemented (for example, the server's DeleteKey handler returns Unimplemented while core implements DeleteKey). `api.wiki/12-Deployment-Modes.md` (§ Introduction: Choosing Where the API Lives); `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`KeyManagementHandler.DeleteKey`). |
| Compatibility and releases | Preserve field/enum numbers, names and oneof membership. Reserve removals, but FILE breaking can still reject them. Distinguish wire v1, Git v0.x tags and artifact api_version. `api/proto/buf.yaml` (`breaking.use`); `api/proto/messages/key_management.proto` (`CreateKeyRequest`); `api/proto/messages/metadata.proto` (`OperationMetadata`). |

## Review procedure

1. Read the changed source, generated type and real consumer; trace request inputs
	through core conversion, policy, provider dispatch and response construction.
2. Classify each field: caller intent/input, algorithm configuration, provider output,
	governance, public metadata or provider-private material. Reject ownership leakage.
3. Inspect tests for omitted oneofs, unknown/present-false properties, mismatched
	templates, missing output, negative policy decisions and old-version replay.
4. Check source compatibility from `api/proto/`: `buf lint`, `buf build`, then
	`buf breaking --against '../.git#ref=main,subdir=proto'`. The publish workflows in
	`api/.github/workflows/` run only `buf lint`; breaking is review-only.
5. Require consumer tests and publication/dependency updates for a real contract
	change. Do not hand-edit generated files or claim unrun checks passed.
6. Report pass/gaps/unconfirmed with evidence. If attached to a PR, post the review
	using `<!-- factory:artifact {"kind":"review"} -->`; do not create a PR merely to run this skill.

## Known disagreements to avoid

- Count RPCs and services in `api/proto/services/` before quoting a number; the wiki's counts are stale.
- Scope/template is not mutually exclusive, and template-only key creation is not
  supported by the current core without a scope.
- OperationMetadata carries key_version, a typed provider_output, api_version,
  user_context and digest_hash, not a free-form parameter map.
- The wiki's XTS-as-AEAD and no-template-SecurityGuarantees claims are stale.
- Provider Go bindings are published from `citius-server/proto/server/provider/` to
  `citius-provider-go`; compare the version a consumer's go.mod pins with the source
  before asserting provider contract parity.
