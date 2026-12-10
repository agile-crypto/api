---
name: intent-api-design
description: "Review Citius RPC, message, domain and SDK changes against the intent-based API: scopes, typed parameters, templates, properties, policy and metadata. Use before planning or reviewing public cryptographic contracts and their consumers."
---
# Intent-based API design review

Review actual schema and consumers before using a design example. Record a failure
with workspace-relative path:line and a concrete request/response consequence.
Source snapshot: `api@60aa503`, `citius-core@2d50ccb` and `citius-server@7df13bd`.

## Source of truth

Public sources are `api/proto/{types,messages,services}/`, wire package `caas.crypto.v1`.
Provider sources are `citius-server/proto/server/provider/`, wire package `caas.provider.v1`.
Runtime conversions and policy/orchestration live in core; bindings carry transport types.
Read `api.wiki/01-Intent-Based-API-Design.md` through `14-End-to-End-Workflows.md`
for rationale, not literal field/Go examples. Older server API_PHILOSOPHY,
PROTO_API_STATUS, PROTO_API_AUDIT_PLAN and BUF_VALIDATION_GUIDE contain stale paths/claims.
Use current proto/code when prose disagrees.

## Review questions

| Check | Current contract / evidence |
|---|---|
| Scope, not algorithm-shaped intent | A scope names caller input shape and a primitive security boundary. Do not invent per-algorithm or PQ-only scopes. `api/proto/types/common.proto:15`; `api/proto/types/common.proto:259`. |
| Explicit selection is allowed | Create/Transform scope and optional template_id are separate fields, NOT an XOR oneof. Current core requires policy and concrete scope even when template_id is pinned; template must match scope/policy. `api/proto/messages/key_management.proto:105`; `api/proto/messages/key_management.proto:109`; `citius-core/service/key_orchestrator_impl.go:144`; `citius-core/service/key_orchestrator_impl.go:148`. |
| Three parameter owners | Templates own key size/curve/padding/configured hash; providers own nonce/IV/output encoding; callers supply application AAD, domain context, tweak or KDF inputs. Operational inputs must not be abstracted away. `api/proto/types/templates.proto:28`; `api/proto/types/operation_params.proto:65`; `api/proto/types/operation_params.proto:84`; `api/proto/messages/metadata.proto:276`. |
| Typed and explicit inputs | Required public scope_params oneofs distinguish NoParams from missing intent. Protovalidate needs an explicit runtime call; descriptors alone do not validate. `api/proto/messages/encryption.proto:25`; `api/proto/types/operation_params.proto:49`; `citius-server/internal/provider/software/reqvalidate.go:48`. |
| Presence and properties | Optional false is different from unstated. Keep required filter properties in ScopeSpecification and informational guarantees in scoped capabilities with template-level fallback; do not equate FIPS approval with module certification. `api/proto/types/common.proto:259`; `api/proto/types/templates.proto:247`; `api/proto/types/templates.proto:333`; `api/proto/types/implementation.proto:16`. |
| Primitive separation | XTS is disk confidentiality, not AEAD. Use disk_encryption/DISK_ENCRYPTION_SCOPE_STANDARD and its tweak contract, not stale AEAD_SCOPE_TWEAKABLE examples. `api/proto/types/common.proto:106`; `api/proto/types/common.proto:555`. |
| Metadata ownership and replay | Preserve complete metadata: uint32 key_version, typed provider_output, api_version, user_context and digest_hash. User context is NOT authenticated identity. Providers return output only; core owns the envelope. `api/proto/messages/metadata.proto:308`; `api/proto/messages/metadata.proto:343`; `api/proto/messages/metadata.proto:354`. |
| Prehashed signatures | DigestSign chooses a key-accepted hash and validates digest size; DigestVerify takes metadata.digest_hash, not a separate hash argument. `api/proto/types/common.proto:303`; `api/proto/messages/signing.proto:88`; `api/proto/messages/signing.proto:112`. |
| Discovery is not a universal RPC registry | ListTemplates/GetTemplate/ListScopes describe templates/scopes; ProviderService describes execution options. A new RPC is not automatically enumerated there. Non-artifact Update/Final/status calls need not invent metadata fields. `api/proto/services/discovery_service.proto:64`; `api/proto/messages/encryption.proto:101`; `api/proto/messages/encryption.proto:244`. |
| Stable names and lifecycle | Rotate, transform, migrate, state transition and destroy have distinct contracts; use the key service, versions and explicit migration strategy. KEM returns named-key metadata, not public raw shared_secret bytes. `api/proto/services/key_management_service.proto:34`; `api/proto/messages/key_encapsulation.proto:17`; `api/proto/messages/key_encapsulation.proto:34`. |
| Policy remains governance | Policy document is opaque with a format identifier. Authorization is distinct from template policy; adding a field/RPC is not proof that the consumer supports it. `api/proto/messages/policy.proto:18`; `citius-plans/GOLDEN_RULES.md:45`. |
| Deployment parity is verified, not assumed | Compare supported embedded and remote paths, errors, presence and metadata. The five-mode wiki is a design target; generated RPCs and deployment diagrams do not prove every mode is implemented. `api.wiki/12-Deployment-Modes.md:9`; `citius-server/internal/grpc/keymanagement/key_management_handler.go:156`. |
| Compatibility and releases | Preserve field/enum numbers, names and oneof membership. Reserve removals, but FILE breaking can still reject them. Distinguish wire v1, Git v0.x tags and artifact api_version. `api/proto/buf.yaml:7`; `api/proto/messages/key_management.proto:99`; `api/proto/messages/metadata.proto:336`. |

## Review procedure

1. Read the changed source, generated type and real consumer; trace request inputs
	through core conversion, policy, provider dispatch and response construction.
2. Classify each field: caller intent/input, algorithm configuration, provider output,
	governance, public metadata or provider-private material. Reject ownership leakage.
3. Inspect tests for omitted oneofs, unknown/present-false properties, mismatched
	templates, missing output, negative policy decisions and old-version replay.
4. Check source compatibility from `api/proto/`: `buf lint`, `buf build`, then
	`buf breaking --against '../.git#ref=main,subdir=proto'`. These commands were
	confirmed; breaking is review-only and currently fails for removed key fields.
5. Require consumer tests and publication/dependency updates for a real contract
	change. Do not hand-edit generated files or claim unrun checks passed.
6. Report pass/gaps/unconfirmed with evidence. If attached to a PR, post the review
	using `<!-- factory:artifact {"kind":"review"} -->`; do not create a PR merely to run this skill.

## Known disagreements to avoid

- Current public API has 98 unary RPCs across seven services, not 90/91.
- Scope/template is not mutually exclusive, and template-only key creation is not
  supported by the current core without a scope.
- Metadata has five fields and a typed provider output, not a free-form parameter map.
- The wiki's XTS-as-AEAD and no-template-SecurityGuarantees claims are stale.
- Provider generated key_context/context/constraints outpace the current source;
  first reconcile that source/output boundary before asserting provider contract parity.
