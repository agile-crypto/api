# Wire, persistence, consumer and error contracts

## Three namespaces, not one protocol

| Contract | Canonical source and package | Generated identity |
|---|---|---|
| Public | `api/proto`; `caas.crypto.v1` | `github.com/agile-crypto/citius-api-go/gen/go/{types,messages,services}`; separate Python `citius_api.*` |
| Provider | `citius-server/proto/server/provider`; `caas.provider.v1` | `github.com/agile-crypto/citius-provider-go/gen/provider` |
| Persisted storage | `citius-core/proto/store`; `caas.storage.v1` | `github.com/agile-crypto/citius-core/store` |

Evidence: `api/proto/messages/key_management.proto:5`; `api/proto/messages/key_management.proto:7`;
`citius-server/proto/server/provider/key_management.proto:3`; `citius-server/proto/server/provider/key_management.proto:4`;
`citius-core/proto/store/key.proto:3`; `citius-core/proto/store/key.proto:4`.
Server `proto/server/store` is an older duplicate with `citius-server/gen/go/server/store`
as go_package; the vault key adapter imports canonical core storage instead.
Evidence: `citius-server/proto/server/store/key.proto:4`; `citius-server/vault-storage/key/vault_repository.go:12`.

The public barrel has Go package `api` at physical `gen/go`, not `gen/go/api`.
Evidence: `api/proto/api.proto:7`; `citius-api-go/gen/go/api.pb.go:9`.
Wire package v1, Git/module v0.x releases, C library/SONAME and OperationMetadata.api_version
are different version axes; none substitutes for a compatibility comparison.
Metadata defines major.minor and empty-as-1.0 semantics: `api/proto/messages/metadata.proto:336`.

## Compatibility obligations

- Preserve published field/enum numbers and names. Use fresh numbers for additions; never repurpose a gap without checking history.
- Preserve field types, presence and oneof membership; additive source changes can still break Go interfaces, SDKs or persisted records.
- Reserve removed numbers AND names. Current public CreateKey reserves 4/provider_configuration;
  KeyMetadata reserves 13/extractable; ImportKey and KeyState have corresponding reservations.
  Evidence: `api/proto/messages/key_management.proto:99`; `api/proto/messages/key_management.proto:167`;
  `api/proto/messages/key_management.proto:362`; `api/proto/messages/key_management.proto:789`.
- Reservations prevent reuse, not FILE deletion diagnostics. Public/core/server configure FILE;
  BASIC lint excludes legacy/package-layout checks. No workflow invokes breaking today.
  Evidence: `api/proto/buf.yaml:7`; `api/proto/buf.yaml:10`; `api/proto/buf.yaml:13`;
  `citius-server/proto/buf.yaml:7`; `citius-core/proto/buf.yaml:6`.
- Persisted GenerateKeyResponse is the ENTIRE serialized provider message, not raw private bytes.
  Preserve key_material=1, public_key_bytes=2, output=3, private encoding=5 and public encoding=6.
  Provider field 4 is a gap, not a verified reservation. Check history before allocating it.
  Evidence: `citius-server/proto/server/provider/key_management.proto:35`; `citius-server/proto/server/provider/key_management.proto:40`;
  `citius-server/proto/server/provider/key_management.proto:56`; `citius-core/service/key_orchestrator_impl.go:428`.
- Canonical stored KeyVersion retains material fields 6/7 and reserves old extractable=15;
  exportability=18 and generated_in_provider=19 are distinct new fields.
  Evidence: `citius-core/proto/store/key.proto:34`; `citius-core/proto/store/key.proto:38`;
  `citius-core/proto/store/key.proto:62`; `citius-core/proto/store/key.proto:73`; `citius-core/proto/store/key.proto:75`.

## Generation and release consumers

| Boundary | Actual mechanism | Contract consequence / evidence |
|---|---|---|
| Public Go | api `publish` job: buf lint/generate, copy full generated tree, reconstruct go.mod, tidy/build, generated/source-ref PR | No independent Go destination CI/drift check found; `api/.github/workflows/publish-citius-api-go.yml:39`; `api/.github/workflows/publish-citius-api-go.yml:92`; `api/.github/workflows/publish-citius-api-go.yml:109` |
| Public Python | Python/pyi/gRPC plugins, package into citius_api namespace, build/import wheel and pip check; recorded source SHA | Binding distribution is not raw gen/python; `api/proto/buf.gen.python.yaml:4`; `api/.github/workflows/publish-citius-api-python.yml:67`; `api/.github/workflows/publish-citius-api-python.yml:97` |
| Python drift template | Generated destination workflow regenerates its recorded API SHA and diffs the distribution | Real template, not verified remote installation/current-main parity; `api/scripts/templates/verify-citius-api-python.yml:70`; `api/scripts/templates/verify-citius-api-python.yml:111` |
| Provider Go | Server provider-v* tag/dispatch; generate only server/provider, copy staging path to gen/provider, tidy/build and PR | Storage is not copied; no breaking/drift gate; `citius-server/.github/workflows/publish-citius-provider-go.yml:17`; `citius-server/.github/workflows/publish-citius-provider-go.yml:47`; `citius-server/.github/workflows/publish-citius-provider-go.yml:85` |
| Core/domain/server | Core Backend uses provider requests; server uses public bindings and core metadata projection | New provider fields must reach actual requests/results, not only descriptors; `citius-core/provider/backend.go:61`; `citius-core/service/key_orchestrator_impl.go:406`; `citius-core/service/key_metadata.go:71` |
| Go SDK | API v0.1.0 and core v0.1.1; client-generated RPC adapter, separate embedded module | Update/test wrappers and embedded separately; `citius-go-sdk/go.mod:6`; `citius-go-sdk/go.mod:7`; `citius-go-sdk/embedded/go.mod:6`; `citius-go-sdk/Makefile:31` |
| Python SDK | Full-commit pin to citius-api-python; imports citius_api messages and stubs | Validate against the new distribution and its Python floor; `citius-python-sdk/pyproject.toml:12`; `citius-python-sdk/pyproject.toml:14`; `citius-python-sdk/src/citius_sdk/services/key_management.py:6` |
| UI | Session-bound SDK clients plus direct generated-message use; editable sibling SDK uv source | SDK bump and UI serialization/errors/forms require review; `citius-ui/src/citius_ui/grpc_client/client.py:54`; `citius-ui/pyproject.toml:28`; `citius-ui/src/citius_ui/grpc_client/serialization.py:54` |
| C | Independent in-process stub library and descriptor-based vocabulary/manifest/field checks | Not a generated provider/API-Go consumer and not live-server conformance; `citius-c-api/README.md:7`; `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md:18` |

Publication order is required public bindings, then provider bindings, then dependent core/server/SDK/UI updates.
Review replacements explicitly: core and provider-go currently resolve unreleased sibling modules.
Evidence: `citius-core/go.mod:34`; `citius-provider-go/go.mod:23`.
Use the sibling proto-sync skill for exact publication/tag/provenance steps; do not reproduce them here.

## Error vocabularies and mapping

Do not equate three numeric vocabularies: core errors.Code (0–13), gRPC codes, and public CryptoErrorCode.
Core `Code` is iota-based; public `CryptoErrorCode` has grouped values and documented ErrorInfo usage.
Evidence: `citius-core/errors/codes.go:7`; `citius-core/errors/codes.go:10`; `api/proto/types/common.proto:787`.

| Core input | Northbound gRPC status | Evidence |
|---|---|---|
| nil | OK / nil error | `citius-core/errors/codes.go:30`; `citius-server/internal/grpc/status/status.go:42` |
| NotFound, KeyNotFound, PolicyNotFound, TemplateNotFound, ProviderNotFound | NotFound | `citius-core/errors/codes.go:38` |
| PolicyViolation | PermissionDenied | `citius-core/errors/codes.go:41` |
| InvalidArgument | InvalidArgument | `citius-core/errors/codes.go:43` |
| AlreadyExists | AlreadyExists | `citius-core/errors/codes.go:45` |
| NotImplemented | Unimplemented | `citius-core/errors/codes.go:47` |
| Unauthenticated | Unauthenticated | `citius-core/errors/codes.go:49` |
| Unavailable | Unavailable | `citius-core/errors/codes.go:51` |
| DataLoss | DataLoss | `citius-core/errors/codes.go:53` |
| FailedPrecondition | FailedPrecondition | `citius-core/errors/codes.go:55` |
| Internal, unknown Code, non-domain error | Internal | `citius-core/errors/codes.go:57`; `citius-server/internal/grpc/status/status.go:50` |

Handlers must use ToStatusError, never construct status.Error/Errorf/New/Newf directly.
A1 returns outer Message only, even if empty; Wrapped/Op stay off the wire.
A2 logs a non-domain error and returns exactly `internal error` with Internal.
Evidence: `citius-server/internal/grpc/status/status.go:47`; `citius-server/internal/grpc/status/status.go:49`;
`citius-server/internal/grpc/status/status.go:54`; `citius-server/.golangci.yml:83`.
No CryptoErrorCode/ErrorInfo details are added by this mapper. That is a documented contract gap,
not permission to expose inner causes or replace the A1 decision. Remote domain adapters would
need a distinct internal detail contract; the northbound mapping deliberately loses Code/Op.
Evidence: `api/proto/types/common.proto:790`; `citius-server/internal/grpc/status/status.go:36`.
Python maps selected statuses to subclasses and otherwise keeps code/message on CitiusError;
UI maps selected subclasses to ResultStatus. Transport deadlines are not core Code ordinals.
Evidence: `citius-python-sdk/src/citius_sdk/errors.py:61`; `citius-python-sdk/src/citius_sdk/errors.py:74`;
`citius-ui/src/citius_ui/grpc_client/serialization.py:28`.
C's generated crypto return codes instead satisfy `agc_rc = -(1000 + wire_value)`;
local ABI/allocation errors occupy a separate vocabulary.
Evidence: `citius-c-api/conformance/tier1_vocabulary.py:12`; `citius-c-api/tools/gen_agc_types.py:48`.

## Metadata and C conformance

Preserve OperationMetadata fields 1–5: key_version, typed provider_output, api_version,
user_context and digest_hash. Providers own output only; core owns the surrounding envelope.
An absent algorithm_output is a provider violation; explicit no_output is valid.
User context is unauthenticated; replay uses the original version/output, not current defaults.
Evidence: `api/proto/messages/metadata.proto:274`; `api/proto/messages/metadata.proto:276`;
`api/proto/messages/metadata.proto:315`; `api/proto/messages/metadata.proto:321`;
`api/proto/messages/metadata.proto:343`; `api/proto/messages/metadata.proto:354`.
C conformance is pinned to server commit 476f9dd1ef20dedbbe7483474cc71acf41637445, 90 RPCs;
the current public API has 98. Its YAML files are rpc_manifest and DIVERGENCES, not universal
cross-SDK security/KAT cases. No other conformance YAML suite was found in the scoped repos.
Evidence: `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md:19`;
`citius-c-api/conformance/tier1b_surface.py:38`; `citius-c-api/conformance/DIVERGENCES.yaml:23`.
Tier1c_fields is a token-presence heuristic with declared reverse/nesting/type-name blind spots.
ABI conformance can exit 0 on missing tool or baseline. Keep struct_size/AGC_INIT/three-valued
booleans intact; do not treat the return code alone as proof that ABI was checked.
Evidence: `citius-c-api/conformance/tier1c_fields.py:32`; `citius-c-api/conformance/tier4_abi_baseline.sh:31`;
`citius-c-api/conformance/tier4_abi_baseline.sh:49`; `citius-c-api/include/agc/agc_abi.h:62`;
`citius-c-api/include/agc/agc_abi.h:91`.

## How a change declares its contracts

In `citius-plans/changes/<id>/design.md`, Contract rows declare Symbol, Change, Before,
After, Errors, Breaking and Rules. impact.json records the contract commit's changed exported
symbols, compatibility and reached RPCs. Flow changes declares RPC/Steps/Tasks/Note and links
after pages; a justified `*` row covers reached RPCs whose arrows do not change.
Evidence: `citius-plans/PLAN_FORMAT.md:39`; `citius-plans/PLAN_FORMAT.md:50`;
`citius-plans/PLAN_FORMAT.md:60`; `citius-plans/PLAN_FORMAT.md:69`; `citius-plans/PLAN_FORMAT.md:77`.
This declaration/check format is not a claim that every protobuf, Python or C ABI change is
discovered mechanically. Keep the cross-repository consumer review explicit.